#!/usr/bin/env python3
"""Quality check a finished video before anyone else sees it.

   studio qc <video> [--job <video folder>] [--size 1080x1920] [--seconds 30-60] [--lufs -14] [--captions file.srt]
             [--must "phrase"] [--never "phrase"] [--silent] [--no-words] [--language en|auto]

With --job it reads <video folder>/checks.json (same names: size, seconds, lufs, must, never, captions, silent, language) and
writes work/qc/: QC.md, QC.json and the pictures that still have to be LOOKED at. FAIL stops delivery. Exit code 1 = something failed."""
import datetime, hashlib, json, os, re, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vid

a = sys.argv[1:]
VAL = {"--job", "--size", "--seconds", "--lufs", "--captions", "--must", "--never", "--language"}
FLAG = {"--silent", "--no-words"}
opt, pos, i = {}, [], 0
while i < len(a):
    if a[i] in VAL:
        k = a[i][2:]
        opt.setdefault(k, []).append(a[i + 1]) if k in ("must", "never") else opt.update({k: a[i + 1]})
        i += 2
    elif a[i] in FLAG:
        opt[a[i][2:]] = True
        i += 1
    elif a[i].startswith("--"):
        sys.exit(f"Unknown option {a[i]}\n{__doc__}")
    else:
        pos.append(a[i])
        i += 1
if not pos:
    sys.exit(__doc__)
V = os.path.abspath(os.path.expanduser(pos[0]))
os.path.exists(V) or sys.exit(f"No such file: {V}")
job = os.path.abspath(os.path.expanduser(opt["job"])) if opt.get("job") else None
if job and os.path.exists(f"{job}/checks.json"):
    opt = {**json.load(open(f"{job}/checks.json")), **opt}
out = f"{job}/work/qc" if job else os.path.splitext(V)[0] + " - QC"
os.makedirs(out, exist_ok=True)
F, W, G = [], [], []      # fail, warn, good


def check(ok, good, bad, warn=False):
    (G if ok else (W if warn else F)).append(good if ok else bad)


def ts(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


P = vid.probe(V)
T = P["dur"]
# ---- the file itself
size = opt.get("size")
if size:
    check(f"{P['w']}x{P['h']}" == size, f"Size {size}", f"Size is {P['w']}x{P['h']}, should be {size}")
else:
    check((P["w"], P["h"]) in ((1080, 1920), (1920, 1080), (1080, 1080), (1080, 1350), (3840, 2160), (2160, 3840)), f"Size {P['w']}x{P['h']}", f"Unusual size {P['w']}x{P['h']}", True)
check(P["vcodec"] == "h264" and P["pix"] == "yuv420p", "Plays everywhere (H.264, 8-bit)", f"Video is {P['vcodec']} {P['pix']}: export H.264 yuv420p so every phone plays it")
check(P["transfer"] not in ("smpte2084", "arib-std-b67"), "Normal colour (not HDR)", "Colours are HDR and will look washed out: convert to bt709")
_n, _d = P["rfps"].split("/")
stated = int(_n) / max(1, int(_d))
check(23 <= P["fps"] <= 61 and abs(P["fps"] - stated) < 0.05, f"Frame rate {P['fps']:.3g}", f"Frame rate is uneven or odd ({P['fps']:.2f} average, {stated:.2f} stated)", True)
sec = opt.get("seconds")
if sec:
    lo, hi = (float(x) for x in re.split(r"\s*-\s*", str(sec))) if not isinstance(sec, list) else sec
    check(lo <= T <= hi, f"Length {T:.1f} s", f"Length is {T:.1f} s, the brief says {lo:g} to {hi:g}")
if P["audio"]:
    check(abs(P["vdur"] - P["adur"]) < 0.15, "Sound and picture are the same length", f"Sound ({P['adur']:.2f} s) and picture ({P['vdur']:.2f} s) differ in length", abs(P["vdur"] - P["adur"]) < 0.4)

# ---- picture faults
r = vid.run(["ffmpeg", "-hide_banner", "-nostats", "-i", V, "-an", "-vf", "scale=480:-2,blackdetect=d=0.06:pix_th=0.06:pic_th=0.985,freezedetect=n=-62dB:d=2.5", "-f", "null", "-"]).stderr
blk = [(float(x), float(y)) for x, y in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r)]
mid = [(x, y) for x, y in blk if x > 0.3 and y < T - 0.5]
check(not (blk and blk[0][0] < 0.04), "First frame has a picture", "The first frame is black: it becomes the thumbnail")
check(not mid, "No black gaps", "Black gap at " + ", ".join(f"{ts(x)} ({y - x:.2f} s)" for x, y in mid[:6]), all(y - x < 0.2 for x, y in mid))
frz = list(zip([float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r)], [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", r)]))
frz = [(x, d) for x, d in frz if x + d < T - 0.4]
check(not frz, "Nothing is frozen", "Picture stands still at " + ", ".join(f"{ts(x)} for {d:.1f} s" for x, d in frz[:6]), all(d < 4 for _, d in frz))
C, odd = vid.cuts(V)
edges = [0.0] + [c for c in C if 0.02 < c < T - 0.02] + [T]
flash = [(x, b - x) for x, b in zip(edges, edges[1:]) if b - x < 2.6 / max(1, P["fps"])]
check(not flash, "No flash frames", "Shot of only 1 or 2 frames at " + ", ".join(ts(x) for x, _ in flash[:8]))
pops = [x.get("t", x.get("start", 0)) for x in odd if "flash" in json.dumps(x).lower()]
check(not pops, "No sudden flashes", "Sudden flash at " + ", ".join(ts(x) for x in pops[:8]) + " (fine if it is meant)", True)
longest = max(b - x for x, b in zip(edges, edges[1:]))

# ---- sound
words = []
if opt.get("silent"):
    G.append("Made to play without sound")
elif not P["audio"]:
    F.append("There is no sound at all")
else:
    L = vid.loudness(V)
    want = float(opt.get("lufs", -14))
    if L["lufs"] is None:
        F.append("The sound could not be measured")
    else:
        check(abs(L["lufs"] - want) <= 2, f"Loudness {L['lufs']} LUFS", f"Loudness is {L['lufs']} LUFS, should be about {want:g} (within 2)")
        check((L["peak"] or -9) <= -0.5, f"Peaks at {L['peak']} dB", f"Sound peaks at {L['peak']} dB: it will crackle on phones. Keep it under -1", (L["peak"] or -9) <= 0)
    st = vid.pcm(V, 16000, 2)
    if P["channels"] >= 2 and len(st):
        l, rr = (vid.db(np.sqrt((st[:, k] ** 2).mean())) for k in (0, 1))
        check(abs(l - rr) < 4, "Sound is even left and right", f"Sound is {abs(l - rr):.0f} dB louder on the {'left' if l > rr else 'right'} side")
    s = st.mean(1) if len(st) else np.zeros(1, np.float32)
    sil = [x for x in vid.silences(s, min_len=0.9) if x[1] < T - 0.4]
    check(not sil, "No dead air", "Silence at " + ", ".join(f"{ts(x)} ({y - x:.1f} s)" for x, y in sil[:6]), all(y - x < 1.6 for x, y in sil))
    tail = vid.db(np.sqrt((s[-800:] ** 2).mean())) if len(s) > 800 else -90
    check(tail < -30, "Sound ends cleanly", f"Sound is still at {tail:.0f} dB on the last frame: the last word or the music is chopped", True)
    if not opt.get("no-words"):
        try:
            words = vid.transcribe(V, f"{out}/words.json", opt.get("language", "en"))
        except (SystemExit, Exception) as e:
            W.append("The words could not be checked: " + (str(e).splitlines()[0] if str(e) else type(e).__name__))

clean = lambda x: re.sub(r"[^\w']+", "", x.lower().replace("’", "'"))
if len(words) > 8:
    tx = [clean(w["text"]) for w in words]
    open(f"{out}/transcript.txt", "w", encoding="utf-8").write(" ".join(w["text"] for w in words))
    ok = {"very", "really", "no", "yes", "so", "bye", "ha", "had", "that", "much", "many", "more", "blah", "never", "again", "and", "go"}
    st2 = [words[k]["start"] for k in range(len(tx) - 1) if tx[k] and tx[k] == tx[k + 1] and tx[k] not in ok]
    check(not st2, "No stuttered words", "The same word twice in a row at " + ", ".join(ts(t) for t in st2[:8]) + " (listen)", True)
    rep, k = [], 0
    while k < len(tx) - 8:
        for n in range(8, 3, -1):
            g = tx[k:k + n]
            j = next((j for j in range(k + n, min(k + n + 7, len(tx) - n + 1)) if tx[j:j + n] == g), None)
            if j:
                rep.append((words[k]["start"], " ".join(g)))
                k += n
                break
        k += 1
    check(not rep, "No repeated lines (missed retakes)", "A line is said twice: " + "; ".join(f"{ts(t)} \"{x}\"" for t, x in rep[:4]))
    gaps = [(x["end"], y["start"] - x["end"]) for x, y in zip(words, words[1:]) if y["start"] - x["end"] > 1.1]
    check(not gaps, "No long pauses", "Long pause in the speech at " + ", ".join(f"{ts(t)} ({d:.1f} s)" for t, d in gaps[:6]), True)
    if T < 180:
        check(words[0]["start"] < 0.7, "Speech starts right away", f"The first word only comes at {words[0]['start']:.1f} s", True)
    fill = [w["start"] for w in words if clean(w["text"]) in ("um", "uh", "umm", "uhh", "erm")]
    check(not fill, "No ums", f"{len(fill)} um/uh left in, at " + ", ".join(ts(t) for t in fill[:8]), True)
    said = " ".join(tx)
    norm = lambda x: " ".join(filter(None, (clean(y) for y in x.split())))
    for x in opt.get("must", []):
        check(norm(x) in said, f'Says "{x}"', f'Never says "{x}", which the brief asks for (check the transcript)', True)
    for x in opt.get("never", []):
        check(norm(x) not in said, f'Does not say "{x}"', f'Says "{x}", which the brief rules out')
    cap = opt.get("captions")
    if cap and job and not os.path.isabs(cap):
        cap = f"{job}/{cap}"
    if cap and os.path.exists(cap):
        raw = open(cap, encoding="utf-8", errors="ignore").read()
        raw = re.sub(r"(?m)^\d+\s*$|^[\d:,.]+\s*-->.*$|<[^>]+>", " ", raw)
        c = [x for x in (clean(y) for y in raw.split()) if x]
        import difflib
        bits = [(tx[x1:x2], c[y1:y2], words[min(x1, len(words) - 1)]["start"]) for op, x1, x2, y1, y2 in difflib.SequenceMatcher(None, tx, c, autojunk=False).get_opcodes() if op != "equal"]
        share = sum(max(len(x), len(y)) for x, y, _ in bits) / max(1, len(tx))
        check(share < 0.06, "Captions match what is said", "Captions differ from the speech: " + "; ".join(f"{ts(t)} said \"{' '.join(x)}\" shown \"{' '.join(y)}\"" for x, y, t in bits[:8]), share < 0.2)

# ---- pictures to look at
tall = P["h"] > P["w"]
cell = 250 if tall else 400
n = min(48, max(8, int(T)))
vid.sheet(V, [T * (k + .5) / n for k in range(n)], f"{out}/1-whole-video.jpg", cell=round(cell * .8), cols=8 if tall else 5)
vid.sheet(V, [k * 0.2 for k in range(min(18, int(T * 5)))], f"{out}/2-first-seconds.jpg", cell=cell)
m = min(12, max(4, int(T / 4)))
vid.sheet(V, [T * (k + .5) / m for k in range(m)], f"{out}/3-safe-zones.jpg", cell=round(cell * 1.4), cols=4 if tall else 3, overlay=True)
near = sorted(set(round(min(T - .05, max(0, c + d)), 3) for c in C[:16] for d in (-.10, -.035, .035, .10)))
if near:
    vid.sheet(V, near, f"{out}/4-every-cut.jpg", cell=round(cell * .8), cols=8 if tall else 4)
vid.sheet(V, [max(0, T - 2 + k * 0.28) for k in range(7)], f"{out}/5-ending.jpg", cell=cell)
pics = sorted(x for x in os.listdir(out) if x.endswith(".jpg"))

sha = hashlib.sha256(open(V, "rb").read()).hexdigest()
res = {"file": V, "sha256": sha, "checked": datetime.datetime.now().isoformat(timespec="minutes"), "pass": not F, "fail": F, "warn": W, "good": G,
       "seconds": round(T, 2), "cuts": len(C), "longest_shot": round(longest, 2), "pictures": pics}
json.dump(res, open(f"{out}/QC.json", "w"), indent=1, ensure_ascii=False)
md = [f"# Quality check: {os.path.basename(V)}", "", "PASSED the automatic checks" if not F else f"NOT READY: {len(F)} thing(s) must be fixed", ""]
for t, rows in (("Must fix", F), ("Check by eye or ear", W), ("Fine", G)):
    if rows:
        md += [f"## {t}", ""] + [f"- {x}" for x in rows] + [""]
md += ["## Still to LOOK at (a computer cannot judge these)", "",
       "- 1-whole-video: does it read as one finished piece, with nothing empty, broken or repeated?",
       "- 2-first-seconds: would a stranger stop scrolling? Is the hook readable and on screen at least 2.5 s?",
       "- 3-safe-zones: no words, faces or logos inside the red areas (the apps cover them).",
       "- 4-every-cut: no jump, flash or half-finished graphic at a cut. Faces not cropped.",
       "- 5-ending: the last word and the call to action land, and nothing is cut off.",
       "- Spelling, names, numbers and prices on screen against the brief. Nothing invented.", ""]
open(f"{out}/QC.md", "w", encoding="utf-8").write("\n".join(md))
print("\n".join(md))
print(f"Pictures: {out}")
sys.exit(1 if F else 0)
