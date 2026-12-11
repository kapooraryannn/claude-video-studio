#!/usr/bin/env python3
"""Measure a reference video so its style can be matched by number, not by guess.

   studio study <video file or link> <output folder> [--no-words] [--language en|auto|hi|ar|...]

Writes into the folder: report.json (the numbers), opening.jpg / shots.jpg / every-second.jpg / cuts.jpg (pictures to look at),
palette.jpg, and MATCH.md: the style sheet Claude fills in by LOOKING at those pictures."""
import json, os, statistics as st, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vid

a = sys.argv[1:]
pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--language")]
if len(pos) < 2:
    sys.exit(__doc__)
src, out = pos[0], os.path.abspath(os.path.expanduser(pos[1]))
lang = a[a.index("--language") + 1] if "--language" in a else "en"
os.makedirs(out, exist_ok=True)

if src.startswith(("http://", "https://")):
    r = subprocess.run(["yt-dlp", "--no-playlist", "-f", "bv*[height<=1920][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b", "--merge-output-format", "mp4",
                        "-o", f"{out}/reference.%(ext)s", src], capture_output=True, text=True)
    f = next((f"{out}/{x}" for x in sorted(os.listdir(out)) if x.startswith("reference.") and not x.endswith((".part", ".json"))), None)
    if r.returncode or not f:
        sys.exit("Could not download that link (Instagram and private posts often need a sign-in). Ask the editor to save the video "
                 "themselves and drop the file in the reference folder.\n" + r.stderr.strip()[-300:])
    src = f
src = os.path.expanduser(src)
os.path.exists(src) or sys.exit(f"No such file: {src}")

P = vid.probe(src)
T = P["dur"]
C, notcuts = vid.cuts(src)
C = [c for c in C if 0.05 < c < T - 0.05]
edges = [0.0] + C + [T]
shots = [round(b - x, 2) for x, b in zip(edges, edges[1:])]
R = {"file": os.path.basename(src), "shape": f"{P['w']}x{P['h']}", "fps": round(P["fps"], 3), "seconds": round(T, 1),
     "pace": {"cuts": len(C), "cuts_per_minute": round(len(C) / T * 60, 1), "shot_seconds_typical": round(st.median(shots), 2),
              "shot_seconds_longest": max(shots), "cuts_in_first_3s": sum(c <= 3 for c in C), "first_cut_at": C[0] if C else None}}

# how much the picture moves between cuts (0 = still, 5+ = busy)
g = vid.small_gray(src)
if len(g) > 2:
    df = np.abs(np.diff(g.astype(np.int16), axis=0)).mean((1, 2))
    m = np.median(df)
    R["motion"] = {"typical": round(float(m), 2), "busy_share": round(float((df > 3).mean()), 2), "still_share": round(float((df < 0.4).mean()), 2)}
    # things that appear without a cut: graphics, captions, zooms
    ev = [round((i + 1) / 10, 1) for i, v in enumerate(df) if v > max(4, m * 4) and not any(abs((i + 1) / 10 - c) < 0.25 for c in C)]
    R["changes_without_a_cut"] = len(ev)
    R["picture_changes_per_minute"] = round((len(C) + len(ev)) / T * 60, 1)

if P["audio"]:
    R["sound"] = vid.loudness(src)
    s = vid.pcm(src)
    tr, _ = vid.rms_track(s)
    floor = float(np.percentile(20 * np.log10(tr), 8))
    R["sound"]["quietest_moments_db"] = round(floor, 1)
    R["sound"]["music_bed"] = "yes, under everything" if floor > -42 else ("maybe, very quiet" if floor > -55 else "none, or it drops out fully")
    R["sound"]["silences_over_0.6s"] = len(vid.silences(s))
if P["audio"] and "--no-words" not in a:
    try:
        W = vid.transcribe(src, f"{out}/words.json", lang)
        if len(W) > 8:
            talk = W[-1]["end"] - W[0]["start"]
            R["speech"] = {"words": len(W), "words_per_minute": round(len(W) / talk * 60), "first_words": " ".join(w["text"] for w in W if w["start"] < 4),
                           "first_word_at": round(W[0]["start"], 2), "last_words": " ".join(w["text"] for w in W[-18:])}
            open(f"{out}/transcript.txt", "w", encoding="utf-8").write(" ".join(w["text"] for w in W))
    except (SystemExit, Exception) as e:
        print("words skipped:", str(e).splitlines()[0] if str(e) else type(e).__name__)

# colours
times = [T * (i + .5) / 12 for i in range(12)]
fr = [x for x in (vid.grab(src, t, 160) for t in times) if x]
if fr:
    tile = Image.new("RGB", (160 * len(fr), fr[0].size[1]))
    for i, x in enumerate(fr):
        tile.paste(x, (160 * i, 0))
    q = tile.quantize(8, method=Image.Quantize.MEDIANCUT)
    pal, n = q.getpalette(), sorted(q.getcolors(), reverse=True)
    R["colours"] = [{"hex": "#%02X%02X%02X" % tuple(pal[i * 3:i * 3 + 3]), "share": round(c / (tile.size[0] * tile.size[1]), 2)} for c, i in n]
    hsv = np.asarray(tile.convert("HSV")).reshape(-1, 3)          # the bright colours, which the list above averages away
    rgb = np.asarray(tile).reshape(-1, 3)
    keep = rgb[(hsv[:, 1] > 120) & (hsv[:, 2] > 120)]
    R["accent_colours"] = []
    if len(keep) > len(rgb) * 0.003:
        aq = Image.fromarray(keep.reshape(1, -1, 3).astype(np.uint8)).quantize(4, method=Image.Quantize.MEDIANCUT)
        ap = aq.getpalette()
        R["accent_colours"] = ["#%02X%02X%02X" % tuple(ap[i * 3:i * 3 + 3]) for c, i in sorted(aq.getcolors(), reverse=True)[:3]]
    pj = Image.new("RGB", (8 * 140, 150), "white")
    d = ImageDraw.Draw(pj)
    for k, c in enumerate(R["colours"]):
        d.rectangle([k * 140, 0, k * 140 + 139, 110], fill=c["hex"])
        d.text((k * 140 + 6, 118), f"{c['hex']} {round(c['share'] * 100)}%", fill="black", font=vid.font(17))
    pj.save(f"{out}/palette.jpg", quality=90)

cell = 250 if P["h"] > P["w"] else 400
vid.sheet(src, [i * 0.25 for i in range(min(20, int(T * 4)))], f"{out}/opening.jpg", cell=cell)
mids = [(x + b) / 2 for x, b in zip(edges, edges[1:]) if b - x > 0.12]
if len(mids) > 48:
    mids = [mids[round(i * (len(mids) - 1) / 47)] for i in range(48)]
vid.sheet(src, mids, f"{out}/shots.jpg", cell=cell if len(mids) < 25 else round(cell * .72), cols=None if len(mids) < 25 else 8)
n = min(60, max(6, int(T)))
vid.sheet(src, [T * (i + .5) / n for i in range(n)], f"{out}/every-second.jpg", cell=round(cell * .72), cols=8)
near = sorted(set(round(min(T - .05, max(0, c + d)), 2) for c in C[:12] for d in (-.12, 0, .06, .16, .3)))
if near:
    vid.sheet(src, near, f"{out}/cuts.jpg", cell=round(cell * .72), cols=10)
json.dump(R, open(f"{out}/report.json", "w"), indent=1, ensure_ascii=False)

pc, so, sp = R["pace"], R.get("sound", {}), R.get("speech", {})
if not os.path.exists(f"{out}/MATCH.md"):
    open(f"{out}/MATCH.md", "w", encoding="utf-8").write(f"""# Style match: {R['file']}

Measured (do not change these):
- {R['shape']}, {R['seconds']} s, {R['fps']} fps
- {pc['cuts']} cuts, {pc['cuts_per_minute']} a minute. Typical shot {pc['shot_seconds_typical']} s, longest {pc['shot_seconds_longest']} s. {pc['cuts_in_first_3s']} cuts in the first 3 s.
- Picture changes of any kind: {R.get('picture_changes_per_minute', '?')} a minute
- Loudness {so.get('lufs', '?')} LUFS, music bed: {so.get('music_bed', 'no sound')}
- Main colours: {', '.join(c['hex'] for c in R.get('colours', [])[:4])}. Bright accents: {', '.join(R.get('accent_colours', [])) or 'none'}
- Speech: {sp.get('words_per_minute', '?')} words a minute. Opens with: "{sp.get('first_words', '')}"

Fill in by LOOKING at opening.jpg, shots.jpg, every-second.jpg and cuts.jpg. Give numbers (pixels, seconds, hex), never adjectives.

- Hook (first 3 s: what is on screen, where, how big):
- Layouts it switches between, and how long each stays:
- Where the speaker sits, and how big the face is:
- Captions (font kind, size, colour, position, words at once, case, how they arrive, which word is highlighted):
- Graphics (what kinds, real or drawn, how they enter and leave):
- Cuts and transitions (hard cut, zoom, whip, blur; what triggers one):
- Camera moves on the speaker (punch-ins, drift):
- Colour and grade:
- Sound effects (on what), music (mood, when it changes):
- How it ends:

What we will match exactly:
-

What we will not copy (their wording, faces, logos, footage, music) and what replaces it:
-

Closest editing style in .claude/skills, and what has to change from its default:
-

What we cannot match with this raw footage, said plainly:
-
""")
print(json.dumps(R, indent=1, ensure_ascii=False))
print(f"\nNow look at the pictures in {out} and fill in MATCH.md.")
