#!/usr/bin/env python3
"""Package a video that passed every check.   studio deliver <video folder> [--video <file>] [--name "Client - Title"] [--force "why"]

Refuses unless (1) the automatic check passed for exactly this file and (2) a reviewer signed it off in work/qc/review.json:
   {"sha256": "<from QC.json>", "verdict": "ship", "by": "final-check", "notes": ["..."]}
--force needs the editor's own reason; it is written into DELIVERY.md."""
import datetime, hashlib, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vid

a = sys.argv[1:]
o = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
job = os.path.abspath(os.path.expanduser(a[0])) if a and not a[0].startswith("--") else sys.exit(__doc__)
q = f"{job}/work/qc"
os.path.exists(f"{q}/QC.json") or sys.exit("This video has not been checked. Run: studio qc <video> --job <video folder>")
Q = json.load(open(f"{q}/QC.json"))
V = os.path.abspath(os.path.expanduser(o("--video") or Q["file"]))
os.path.exists(V) or sys.exit(f"No such file: {V}")
sha = hashlib.sha256(open(V, "rb").read()).hexdigest()
why = []
if sha != Q["sha256"]:
    why.append("the file changed after it was checked: run the check again")
elif not Q["pass"]:
    why.append("it failed: " + "; ".join(Q["fail"]))
rv = json.load(open(f"{q}/review.json")) if os.path.exists(f"{q}/review.json") else {}
if rv.get("sha256") != sha:
    why.append("nobody has reviewed this exact file yet (final-check agent, work/qc/review.json)")
elif rv.get("verdict") != "ship":
    why.append("the reviewer asked for fixes: " + "; ".join(rv.get("notes", [])))
force = o("--force")
if why and not force:
    sys.exit("NOT DELIVERED\n- " + "\n- ".join(why))
name = re.sub(r'[\\/:*?"<>|]+', " ", o("--name") or os.path.splitext(os.path.basename(V))[0]).strip()
F = f"{job}/final"
os.makedirs(F, exist_ok=True)
dst = f"{F}/{name}.mp4"
if os.path.abspath(V) != dst:
    shutil.copy2(V, dst)
files = [dst]
P = vid.probe(dst)
if os.path.getsize(dst) > 30e6:                     # a small copy for WhatsApp and phones
    ph = f"{F}/{name} - phone copy.mp4"
    br = max(900, min(6000, int(28e6 * 8 / P["dur"] / 1000) - 140))
    long = 1280 if P["dur"] > 60 else 1920
    sc = f"scale=-2:'min({long},ih)'" if P["h"] > P["w"] else f"scale='min({long},iw)':-2"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", dst, "-vf", sc, "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", f"{br}k", "-bufsize", f"{br * 2}k",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", ph], check=True)
    files.append(ph)
cover = f"{F}/{name} - cover.jpg"
im = vid.grab(dst, min(1.2, P["dur"] / 2))
if im:
    im.save(cover, quality=92)
    files.append(cover)
wj = f"{q}/words.json"
if os.path.exists(wj):
    ws = [w for w in json.load(open(wj))["words"] if w.get("type", "word") == "word"]
    t = lambda s: "%02d:%02d:%02d,%03d" % (s // 3600, s % 3600 // 60, s % 60, round(s % 1 * 1000) % 1000)
    rows, cur = [], []
    for w in ws:
        if cur and (len(cur) >= 7 or w["start"] - cur[-1]["end"] > .6 or cur[-1]["text"].rstrip()[-1:] in ".?!"):
            rows.append(cur)
            cur = []
        cur.append(w)
    if cur:
        rows.append(cur)
    if rows:
        srt = f"{F}/{name}.srt"
        open(srt, "w", encoding="utf-8").write("\n".join(f"{i}\n{t(r[0]['start'])} --> {t(r[-1]['end'])}\n{' '.join(x['text'].strip() for x in r)}\n" for i, r in enumerate(rows, 1)))
        files.append(srt)
md = [f"# {name}", "", f"Finished {datetime.date.today().isoformat()}. {P['w']}x{P['h']}, {P['dur']:.1f} s, {os.path.getsize(dst) / 1e6:.1f} MB.", "", "Files:"]
md += [f"- {os.path.basename(x)}" for x in files]
if force:
    md += ["", f"Delivered without passing every check. Reason given: {force}"] + [f"- {x}" for x in why]
if Q.get("warn"):
    md += ["", "Worth a listen before it goes out:"] + [f"- {x}" for x in Q["warn"]]
if rv.get("notes"):
    md += ["", "Reviewer:"] + [f"- {x}" for x in rv["notes"]]
open(f"{job}/DELIVERY.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md))
print("\nIn:", F)
