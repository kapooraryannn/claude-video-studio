"""Shared helpers for the reference study and the quality check: probing, sheets, sound measurements."""
import json, os, re, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd, **k):
    return subprocess.run(cmd, capture_output=True, text=True, **k)


def probe(p):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p])
    if r.returncode:
        sys.exit(f"Cannot read {p}: {r.stderr.strip()}")
    J = json.loads(r.stdout)
    v = next((s for s in J["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in J["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        sys.exit(f"{p} has no picture")
    n, d = (int(x) for x in v["avg_frame_rate"].split("/"))
    rot = next((abs(int(x.get("rotation", 0))) for x in v.get("side_data_list", []) if "rotation" in x), 0)
    w, h = v["width"], v["height"]
    if rot in (90, 270):
        w, h = h, w
    dur = float(J["format"].get("duration") or v.get("duration") or 0)
    return {"w": w, "h": h, "fps": n / d if d else 0, "dur": dur, "vcodec": v["codec_name"], "pix": v.get("pix_fmt"), "transfer": v.get("color_transfer"),
            "vdur": float(v.get("duration") or dur), "adur": float(a.get("duration") or dur) if a else 0, "audio": bool(a),
            "channels": a.get("channels", 0) if a else 0, "acodec": a["codec_name"] if a else None, "size": int(J["format"].get("size", 0)),
            "rfps": v["r_frame_rate"], "afps": v["avg_frame_rate"]}


def font(size):
    for f in (f"{ROOT}/fonts/Inter-Bold.ttf",):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def grab(p, t, w=None):
    vf = ["-vf", f"scale={w}:-2"] if w else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", p, "-frames:v", "1", *vf, "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
    if not r.stdout:
        return None
    import io
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


def safe_overlay(im):
    """Draw where Instagram / TikTok / YouTube Shorts put their own buttons and text (vertical video only)."""
    w, h = im.size
    if h <= w:
        return im
    o = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(o)
    red = (255, 0, 60, 60)
    d.rectangle([0, 0, w, h * 0.11], fill=red)
    d.rectangle([0, h * 0.80, w, h], fill=red)
    d.rectangle([w * 0.88, h * 0.45, w, h * 0.80], fill=red)
    return Image.alpha_composite(im.convert("RGBA"), o).convert("RGB")


def sheet(p, times, out, cols=None, cell=None, labels=None, overlay=False):
    ims = []
    for i, t in enumerate(times):
        im = grab(p, t, cell)
        if im:
            ims.append((im, labels[i] if labels else f"{t:.2f}s"))
    if not ims:
        return None
    cw, ch = ims[0][0].size
    cols = cols or (6 if ch > cw else 4)
    rows = -(-len(ims) // cols)
    S = Image.new("RGB", (cols * (cw + 6) + 6, rows * (ch + 30) + 6), (24, 24, 24))
    d = ImageDraw.Draw(S)
    f = font(18)
    for i, (im, lb) in enumerate(ims):
        x, y = 6 + (i % cols) * (cw + 6), 6 + (i // cols) * (ch + 30)
        S.paste(safe_overlay(im) if overlay else im, (x, y + 24))
        d.text((x + 2, y + 1), lb, fill=(255, 220, 80), font=f)
    S.save(out, quality=86)
    return out


def cuts(p):
    """Hard cuts and shots. HyperFrames' measuring tool when it is installed, else ffmpeg's scene detector."""
    hf = shutil.which("hyperframes")
    if hf:
        r = run([hf, "measure", "cuts", p, "--json"])
        try:
            J = json.loads(r.stdout)
            if J.get("ok"):
                return [c["t"] for c in J["cuts"]], J.get("not_cuts", [])
        except ValueError:
            pass
    r = run(["ffmpeg", "-hide_banner", "-i", p, "-vf", "scale=320:-2,select='gt(scene,0.28)',showinfo", "-an", "-f", "null", "-"])
    return [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)], []


def loudness(p):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-vn", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"])
    s = r.stderr[r.stderr.rfind("Summary:"):]
    g = lambda pat: float(m.group(1)) if (m := re.search(pat, s)) else None
    return {"lufs": g(r"I:\s+(-?[\d.]+) LUFS"), "range": g(r"LRA:\s+(-?[\d.]+) LU"), "peak": g(r"Peak:\s+(-?[\d.]+) dBFS")}


def pcm(p, rate=16000, ch=1):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", str(ch), "-ar", str(rate), "-f", "f32le", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, np.float32)
    return a.reshape(-1, ch) if ch > 1 else a


def db(x):
    return 20 * np.log10(max(float(x), 1e-7))


def rms_track(a, rate=16000, win=0.02):
    n = int(rate * win)
    k = len(a) // n
    return np.sqrt((a[: k * n].reshape(k, n) ** 2).mean(1) + 1e-14), win


def silences(a, rate=16000, floor=-48, min_len=0.6):
    r, win = rms_track(a, rate)
    q = 20 * np.log10(r) < floor
    out, s = [], None
    for i, v in enumerate(list(q) + [False]):
        if v and s is None:
            s = i
        elif not v and s is not None:
            if (i - s) * win >= min_len:
                out.append((round(s * win, 2), round(i * win, 2)))
            s = None
    return out


def transcribe(p, out, language="en"):
    """Word timings through the same door every editing style uses (ElevenLabs or on this computer)."""
    try:
        os.environ.setdefault("STT_ENGINE", json.load(open(f"{ROOT}/local/machine.json")).get("transcriber", "local"))
    except (OSError, ValueError):
        os.environ.setdefault("STT_ENGINE", "local")
    sys.path.insert(0, f"{ROOT}/skills/creator-setup/scripts")
    import tempfile, stt
    with tempfile.TemporaryDirectory() as d:
        f = f"{d}/a.flac"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vn", "-ac", "1", "-ar", "16000", f], check=True)
        J = stt.transcribe(f, language=None if language == "auto" else language)
    json.dump(J, open(out, "w"), ensure_ascii=False)
    return [w for w in J["words"] if w.get("type", "word") == "word"]


def small_gray(p, fps=10, w=96):
    """The whole video as tiny grey frames, for motion and stillness."""
    P = probe(p)
    h = max(2, round(w * P["h"] / P["w"] / 2) * 2)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-an", "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w)
