#!/usr/bin/env python3
"""The studio command. People type ./studio; Claude runs the same commands.

  studio                      menu: pick a client and open Claude in its folder
  studio new "Name" [--video-type] [--copy-style saas-explainer]
                              make a folder for a client or for one type of video
  studio open <name>          open Claude in that folder
  studio list                 every client and video type
  studio video <name> "title" make the folder for one new video
  studio set <name> key=value save a brand answer (--skill <style> for one style only)
  studio build [name|--all]   prepare the editing styles for a client (runs by itself when needed)
  studio status [name]        which editing styles are ready
  studio study <video|link> <folder>    measure a reference video
  studio qc <video> [...]     quality check a finished video
  studio deliver <video folder> [...]   package a video that passed
  studio save ["what changed"]   share client set-ups and lessons with the team (never videos)
  studio update               get the team's latest set-ups and tools
  studio doctor               check this computer
  studio test                 render a 2-second test video
"""
import datetime, filecmp, hashlib, json, os, re, shutil, subprocess, sys

HOME_DIR = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL = f"{ROOT}/local"                       # this computer only, never shared
MACHINE = f"{LOCAL}/machine.json"
KINDS = ("clients", "video-types")
TEXT = (".md", ".py", ".sh", ".css", ".json", ".txt", ".swift", ".html", ".js", ".cjs", ".mjs", ".ts", ".tsx")
FONT_KEYS = ("font_main_bold", "font_main_regular", "font_accent", "font_caption", "font_title")
# answers about this computer, so they are never shared with the team
MACHINE_KEYS = {"transcriber", "sfx_dir", "music_dir", "media_drive", "work_root", "projects_root", "output_rule", "proof_dir"}
MACHINE_SKILL_KEYS = {"broll_dirs", "footage_dir", "library_dir", "footage_drive", "raw_dir", "asset_dirs", "image_dirs", "model_dir",
                      "finals_dir", "downloads_dir", "docs_root", "output_dir", "configured"}
DEFAULT_BRAND = {
    "font_main_name": "Inter", "font_main_bold": {"file": "Inter-Black.ttf"}, "font_main_regular": {"file": "Inter-Bold.ttf"},
    "font_caption_name": "Inter", "font_caption": {"file": "Inter-Bold.ttf"},
    "font_accent_name": "Playfair Display Italic", "font_accent": {"file": "PlayfairDisplay-Italic.ttf"},
    "bg": "#050505", "paper": "#F2F0EC", "grey": "#9A928A", "accent_name": "accent colour",
}
DEFAULT_SKILLS = {
    "business-short-form-reels": {"camera_setup": "varies: look at each raw file and work out its crops before building", "working_style": "build-first"},
    "personal-short-form-reels": {"camera_setup": "varies: look at each raw file and work out its crops before building", "working_style": "build-first"},
}
SFX = f"{ROOT}/skills/media-use/audio/assets/sfx"
SOUNDS = {"woosh": {"file": "whoosh-short.mp3", "peak": -2.1, "max": 0.6}, "swish": {"file": "whoosh.mp3", "peak": -2.1, "max": 0.6}, "swoosh": {"file": "whoosh-cinematic.mp3", "peak": 0.0, "max": 0.6},
          "pop": {"file": "pop.mp3", "peak": -3.2, "max": 0.4}, "shine": {"file": "sparkle.mp3", "peak": 0.0, "max": 0.8}, "swirl": {"file": "riser.mp3", "peak": 0.0, "max": 2.0},
          "accept": {"file": "chime.mp3", "peak": -9.3, "max": 0.5}, "dtext": {"file": "typing.mp3", "peak": -9.0, "max": 0.4}}


def die(msg):
    sys.exit(msg)


def rj(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except FileNotFoundError:
        return {} if d is None else d


def wj(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, indent=2, ensure_ascii=False)
        f.write("\n")


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]


def workspaces():
    out = []
    for k in KINDS:
        d = f"{ROOT}/{k}"
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if os.path.exists(f"{d}/{n}/client.json"):
                out.append((n, k, f"{d}/{n}"))
    return out


def find(name):
    if not name:
        die("Which one? Run: ./studio list")
    s = slugify(name)
    ws = workspaces()
    hit = [w for w in ws if w[0] == s] or [w for w in ws if w[0].startswith(s)]
    if len(hit) != 1:
        die(f'No single client or video type called "{name}". There are: ' + (", ".join(w[0] for w in ws) or "none yet"))
    return hit[0]


def tilde(p):
    return "~" + p[len(HOME_DIR):] if p.startswith(HOME_DIR + "/") else p


def parse(v):
    v = v.strip()
    if v[:1] in "[{" or v in ("true", "false", "null") or re.fullmatch(r"-?\d+(\.\d+)?", v):
        try:
            return json.loads(v)
        except ValueError:
            pass
    return v


def git(*a, check=False):
    p = subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
    if check and p.returncode:
        die(f"git {a[0]} failed:\n{(p.stderr or p.stdout).strip()}")
    return p


# ------------------------------------------------------------------ build: give one client its own copy of every style
def stamp():
    """Changes whenever the shared skills, fonts or this file change, so a client folder knows it is out of date."""
    h = hashlib.sha1()
    for top in ("skills", ".claude/skills", ".claude/agents", "fonts", "tools/studio.py"):
        p = f"{ROOT}/{top}"
        for d, dirs, fs in sorted(os.walk(p)) if os.path.isdir(p) else [(os.path.dirname(p), [], [os.path.basename(p)])]:
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for f in sorted(fs):
                st = os.stat(f"{d}/{f}")
                h.update(f"{d[len(ROOT):]}/{f}:{st.st_size}:{int(st.st_mtime)}".encode())
    return h.hexdigest()[:12]


def machine_mark():
    try:
        return hashlib.sha1(open(MACHINE, "rb").read()).hexdigest()
    except OSError:
        return ""


def is_path(v):
    return isinstance(v, str) and (v.startswith(("/", "~")) or HOME_DIR in v)


def harvest(w):
    """Answers Claude saved while editing go back to client.json (shared) or to local/ (this computer only)."""
    P, B = f"{w}/.studio/profile/profile.json", f"{w}/.studio/built.json"
    if not (os.path.exists(P) and os.path.exists(B)):
        return []
    now, built, C, M = rj(P), rj(B), rj(f"{w}/client.json"), rj(MACHINE)
    L = f"{LOCAL}/workspaces/{os.path.basename(w)}.json"
    loc, changed = rj(L), []
    for k, v in now.items():
        if k == "skills" or built.get(k) == v:
            continue
        if k in MACHINE_KEYS:
            loc.setdefault("brand", {})[k] = v
        elif is_path(v):
            loc.setdefault("brand", {})[k] = v
        else:
            C.setdefault("brand", {})[k] = v
            changed.append(k)
    for s, d in now.get("skills", {}).items():
        for k, v in d.items():
            if k == "configured" or built.get("skills", {}).get(s, {}).get(k) == v:
                continue
            if k in MACHINE_SKILL_KEYS or is_path(v):
                loc.setdefault("skills", {}).setdefault(s, {})[k] = v
            else:
                C.setdefault("skills", {}).setdefault(s, {})[k] = v
                changed.append(f"{s}.{k}")
    if loc:
        wj(L, loc)
    if changed:
        wj(f"{w}/client.json", C)
    wj(B, {k: v for k, v in now.items()})
    return changed


def merged_profile(slug, w):
    C, M, loc = rj(f"{w}/client.json"), rj(MACHINE), rj(f"{LOCAL}/workspaces/{slug}.json")
    p = dict(DEFAULT_BRAND)
    p.update({"transcriber": "local", "work_root": f"~/reel-work/{slug}", "projects_root": f"~/videos/{slug}",
              "output_rule": f"the `final` folder of that video, inside {tilde(w)}/videos/",
              "sfx_dir": tilde(SFX), "proof_dir": f"{tilde(w)}/brand/assets/proof"})
    for src in (C.get("brand", {}), {k: v for k, v in M.items() if k in MACHINE_KEYS}, loc.get("brand", {})):
        p.update({k: v for k, v in src.items() if v not in (None, "")})
    p.setdefault("creator_name", C.get("name", slug))
    p.setdefault("brand_name", C.get("name", slug))
    if not p.get("niche"):
        p["niche"] = C.get("about", {}).get("audience") or C.get("about", {}).get("summary") or ""
    sk = {}
    for src in (DEFAULT_SKILLS, C.get("skills", {}), loc.get("skills", {})):
        for s, d in src.items():
            sk.setdefault(s, {}).update(d)
    p["skills"] = sk
    return {k: v for k, v in p.items() if v not in (None, "")}


def link(src, dst):
    if os.path.lexists(dst):
        if not os.path.islink(dst):
            die(f"{dst} should be a shortcut but is a real folder. Move what is in it to {src}, delete it, and try again.")
        os.remove(dst)
    os.symlink(src, dst)


def build(slug, w, quiet=False):
    if " " in ROOT:
        die(f'The studio folder must not have a space in its path (it is "{ROOT}"). Move it to ~/claude-video-studio and run ./install.sh again.')
    ch = harvest(w)
    if ch and not quiet:
        print("Kept new answers:", ", ".join(ch))
    S, prof = f"{w}/.claude/skills", f"{w}/.studio/profile"
    for d in (f"{w}/brand/assets/fonts", f"{w}/brand/assets/proof", f"{w}/brand/notes", f"{w}/videos", prof):
        os.makedirs(d, exist_ok=True)
    for f in os.listdir(f"{ROOT}/fonts"):
        if not os.path.exists(f"{w}/brand/assets/fonts/{f}"):
            shutil.copy2(f"{ROOT}/fonts/{f}", f"{w}/brand/assets/fonts/{f}")
    link(f"{w}/brand/assets", f"{prof}/assets")
    link(f"{w}/brand/notes", f"{prof}/notes")
    os.makedirs(f"{ROOT}/.tools/node-tools", exist_ok=True)
    link(f"{ROOT}/.tools/node-tools", f"{prof}/tools")
    if not os.path.exists(f"{w}/brand/assets/sfx_map.json"):        # the sounds that come with the studio, until there are better ones
        wj(f"{w}/brand/assets/sfx_map.json", {"dir": SFX, "sounds": SOUNDS})
    p = merged_profile(slug, w)
    wj(f"{prof}/profile.json", p)
    tmp = f"{w}/.claude/skills.new"
    shutil.rmtree(tmp, ignore_errors=True)
    skills_t, prof_t = tilde(S), tilde(prof)
    for src in (f"{ROOT}/skills", f"{ROOT}/.claude/skills"):
        for s in sorted(os.listdir(src)):
            if not os.path.isfile(f"{src}/{s}/SKILL.md") or s in ("creator-setup",):
                continue
            shutil.copytree(f"{src}/{s}", f"{tmp}/{s}", ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    for d, _, fs in os.walk(tmp):
        for f in fs:
            if not f.endswith(TEXT):
                continue
            q = f"{d}/{f}"
            try:
                s = open(q, encoding="utf-8").read()
            except UnicodeDecodeError:
                continue
            t = (s.replace("{H}/.claude/skills", S).replace("$HOME/.claude/skills", S).replace("~/.claude/skills", skills_t)
                  .replace("path.join(os.homedir(),'.claude/creator-profile')", json.dumps(prof))
                  .replace("$HOME/.claude/creator-profile", prof).replace("~/.claude/creator-profile", prof_t))
            if t != s:
                open(q, "w", encoding="utf-8").write(t)
    shutil.rmtree(S, ignore_errors=True)
    os.replace(tmp, S)
    shutil.copytree(f"{ROOT}/.claude/agents", f"{w}/.claude/agents", dirs_exist_ok=True)
    ready, need = [], []
    for s in sorted(os.listdir(S)):
        a = f"{S}/{s}/setup/apply_profile.py"
        if not os.path.exists(a):
            continue
        env = {**os.environ, "CREATOR_PROFILE_DIR": prof, "CREATOR_SKILLS_DIR": S}
        r = subprocess.run([sys.executable, a], capture_output=True, text=True, env=env)
        st = subprocess.run([sys.executable, a, "--status"], capture_output=True, text=True, env=env)
        try:
            j = json.loads(st.stdout)
        except ValueError:
            die(f"{s}: could not be prepared\n{r.stdout}{r.stderr}{st.stderr}")
        (ready if j["configured"] else need).append((s, j["missing_answers"] or re.findall(r"UNFILLED (@@\w+@@)", r.stdout)))
    q = rj(f"{prof}/profile.json")
    wj(f"{w}/.studio/built.json", q)
    wj(f"{w}/.studio/status.json", {"stamp": stamp(), "machine": machine_mark(), "client": hashlib.sha1(open(f"{w}/client.json", "rb").read()).hexdigest(),
                                    "ready": [s for s, _ in ready], "need": {s: m for s, m in need}})
    if not quiet:
        show_status(slug, w)


def fresh(w):
    st = rj(f"{w}/.studio/status.json")
    return (st.get("stamp") == stamp() and st.get("machine") == machine_mark() and os.path.exists(f"{w}/.studio/profile/profile.json") and os.path.isdir(f"{w}/.claude/skills")
            and st.get("client") == hashlib.sha1(open(f"{w}/client.json", "rb").read()).hexdigest())


def prepare(slug, w, quiet=False):
    if not fresh(w):
        if not quiet:
            print(f"Getting {slug} ready (about 10 seconds)...", file=sys.stderr)
        build(slug, w, quiet=True)


def show_status(slug, w):
    st = rj(f"{w}/.studio/status.json")
    if not st:
        print(f"{slug}: not prepared on this computer yet (it happens when you open it)")
        return
    print(f"{slug}: {len(st['ready'])} editing styles ready.")
    for s, m in st["need"].items():
        print(f"  {s} will ask about: {', '.join(m)} (only the first time you use it)")


# ------------------------------------------------------------------ commands
def cmd_new(a):
    kind = "video-types" if "--video-type" in a else "clients"
    style = a[a.index("--copy-style") + 1] if "--copy-style" in a else None
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--copy-style")]
    if not names:
        die('Give it a name: ./studio new "Dubai Realty"')
    name = names[0]
    slug = slugify(name)
    if not slug:
        die("That name needs some letters or numbers (a-z).")
    if slug in [w[0] for w in workspaces()]:
        die(f"{slug} already exists. Open it with: ./studio open {slug}")
    w = f"{ROOT}/{kind}/{slug}"
    shutil.copytree(f"{ROOT}/templates/workspace", w)
    for f in ("CLAUDE.md", "STYLE.md", "LESSONS.md"):
        p = f"{w}/{f}"
        s = open(p, encoding="utf-8").read().replace("{{NAME}}", name).replace("{{SLUG}}", slug)
        open(p, "w", encoding="utf-8").write(s)
    if style:
        _, _, sw = find(style)
        shutil.copy2(f"{sw}/STYLE.md", f"{w}/STYLE.md")
    wj(f"{w}/client.json", {"name": name, "kind": kind[:-1], "created": datetime.date.today().isoformat(), "setup_done": False,
                            "about": {}, "brand": {}, "skills": {}})
    print(f"Made {kind}/{slug}. Next: set up its brand and style.")
    print(w)


def cmd_set(a):
    sk = a[a.index("--skill") + 1] if "--skill" in a else None
    about = "--about" in a
    args = [x for i, x in enumerate(a) if x not in ("--skill", "--about") and (i == 0 or a[i - 1] != "--skill")]
    slug, _, w = find(args[0] if args else "")
    harvest(w)
    C = rj(f"{w}/client.json")
    L = f"{LOCAL}/workspaces/{slug}.json"
    loc = rj(L)
    for kv in args[1:]:
        k, eq, v = kv.partition("=")
        if not eq:
            die(f"Write answers as key=value (got {kv})")
        k, v = k.strip(), parse(v)
        if k in ("setup_done", "name"):
            C[k] = v
        elif about:
            C.setdefault("about", {})[k] = v
        elif sk:
            (loc if k in MACHINE_SKILL_KEYS or is_path(v) else C).setdefault("skills", {}).setdefault(sk, {})[k] = v
        else:
            if k in ("accent", "bg", "paper", "grey") and not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(v)):
                die(f"{k} must be a colour code like #1E6BFF (got {v})")
            if k in FONT_KEYS and isinstance(v, str):
                v = {"file": v}
            (loc if k in MACHINE_KEYS or is_path(v) else C).setdefault("brand", {})[k] = v
    wj(f"{w}/client.json", C)
    if loc:
        wj(L, loc)
    # the generated profile must not be read back over the answer that was just given
    shutil.rmtree(f"{w}/.studio/profile", ignore_errors=True)
    if os.path.exists(f"{w}/.studio/built.json"):
        os.remove(f"{w}/.studio/built.json")
    print("Saved for", slug + ":", ", ".join(x.split("=")[0] for x in args[1:]))


def cmd_video(a):
    if len(a) < 2:
        die('Use: ./studio video dubai-realty "Title of the video"')
    slug, _, w = find(a[0])
    d = f"{w}/videos/{datetime.date.today().isoformat()}-{slugify(a[1]) or 'video'}"
    n, base = 2, d
    while os.path.exists(d):
        d, n = f"{base}-{n}", n + 1
    for x in ("raw", "reference", "work", "final"):
        os.makedirs(f"{d}/{x}")
    s = open(f"{ROOT}/templates/BRIEF.md", encoding="utf-8").read().replace("{{TITLE}}", a[1]).replace("{{CLIENT}}", rj(f"{w}/client.json").get("name", slug))
    open(f"{d}/BRIEF.md", "w", encoding="utf-8").write(s)
    print(d)


def cmd_list(_):
    ws = workspaces()
    if not ws:
        print('Nothing yet. Make the first one: ./studio new "Client name"')
    for k, label in (("clients", "Clients"), ("video-types", "Video types")):
        rows = [x for x in ws if x[1] == k]
        if rows:
            print(label + ":")
        for n, _, w in rows:
            C = rj(f"{w}/client.json")
            print(f"  {n}" + ("" if C.get("setup_done") else "  (brand not set up yet)"))


def cmd_menu():
    ws = workspaces()
    print("\nClaude Video Studio\n")
    for i, (n, k, w) in enumerate(ws, 1):
        print(f"  {i}. {rj(f'{w}/client.json').get('name', n)}" + ("" if k == "clients" else "  (video type)"))
    print("  n. New client or video type\n  u. Get the team's latest\n  q. Quit\n")
    try:
        c = input("Pick one: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return
    if c == "n":
        try:
            name = input("Name of the client or video type: ").strip()
            t = input("Is it (1) a client or (2) a type of video? ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        cmd_new([name] + (["--video-type"] if t == "2" else []))
        slug = slugify(name)
        os.execv(f"{ROOT}/studio", ["studio", "open", slug, "Set up this client. Use the new-client skill."])
    elif c == "u":
        cmd_update([])
    elif c.isdigit() and 1 <= int(c) <= len(ws):
        os.execv(f"{ROOT}/studio", ["studio", "open", ws[int(c) - 1][0]])


def cmd_session(a):
    """Printed into Claude's context when it opens in this folder."""
    d = os.path.abspath(a[0]) if a else os.getcwd()
    M = rj(MACHINE)
    who = f" Editor: {M['editor_name']}." if M.get("editor_name") else " This editor has not answered the set-up questions (local/machine.json): run ./install.sh --questions."
    ws = next((x for x in workspaces() if os.path.realpath(x[2]) == os.path.realpath(d)), None)
    if not ws:
        names = ", ".join(f"{n} ({k})" for n, k, _ in workspaces()) or "none yet"
        print(f"STUDIO: the team folder.{who} Clients and video types: {names}. To edit a video, first settle which one it is for, then work in that folder.")
        return
    slug, kind, w = ws
    C = rj(f"{w}/client.json")
    if not fresh(w):
        try:
            build(slug, w, quiet=True)
        except SystemExit as e:
            print("STUDIO:", e)
    st = rj(f"{w}/.studio/status.json")
    print(f"STUDIO: {C.get('name', slug)} ({kind[:-1]}), folder {w}.{who} {len(st.get('ready', []))} editing styles ready.")
    look = ", ".join(f"{k} {v}" for k, v in C.get("brand", {}).items() if v)
    if look:
        print(f"STUDIO: brand so far: {look}.")
    if not C.get("setup_done"):
        print("STUDIO: the brand is NOT set up yet. Offer to run the new-client skill before the first edit.")
    mine = [s for s in os.listdir(f"{w}/.claude/skills") if os.path.exists(f"{HOME_DIR}/.claude/skills/{s}/setup/apply_profile.py")] if os.path.isdir(f"{w}/.claude/skills") else []
    if mine:
        print(f"STUDIO: this person also has their own copies of {len(mine)} styles in ~/.claude/skills, which Claude Code would load first. "
              f"For this client ALWAYS read the style from {w}/.claude/skills/<style>/SKILL.md instead.")


BIG = 8_000_000
BAD_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mxf", ".braw", ".r3d", ".wav", ".aif", ".aiff", ".flac", ".mp3", ".m4a", ".zip", ".env", ".pem", ".key", ".p12")
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|sk_[a-f0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|xox[abp]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY)")


def bad_files(paths):
    out = []
    for p in paths:
        q = f"{ROOT}/{p}"
        if not os.path.isfile(q):
            continue
        if p.lower().endswith(BAD_EXT) and not p.startswith("skills/"):
            out.append((p, "videos, sound and key files are never shared"))
        elif os.path.getsize(q) > BIG:
            out.append((p, "too big to share (over 8 MB)"))
        else:
            try:
                if SECRET.search(open(q, encoding="utf-8").read()):
                    out.append((p, "looks like it contains a password or key"))
            except UnicodeDecodeError:
                pass
    return out


def cmd_check_staged(_):
    bad = bad_files(git("diff", "--cached", "--name-only", "--diff-filter=ACMR").stdout.splitlines())
    if bad:
        print("Not shared, to keep the team folder safe:")
        for p, why in bad:
            print(f"  {p}: {why}")
        sys.exit(1)


def cmd_save(a):
    if git("rev-parse", "--git-dir").returncode:
        die("This folder is not connected to GitHub. Install it with: gh repo clone kapooraryannn/claude-video-studio")
    for slug, _, w in workspaces():
        harvest(w)
    git("add", "--", "clients", "video-types", check=True)
    staged = git("diff", "--cached", "--name-only", "--", "clients", "video-types").stdout.split("\n")
    staged = [x for x in staged if x]
    bad = bad_files(staged)
    for p, why in bad:
        git("restore", "--staged", "--", p)
        print(f"Left out {p}: {why}")
    staged = [x for x in staged if x not in {p for p, _ in bad}]
    if staged:
        if not git("config", "user.email").stdout.strip():          # git wants to know who is saving
            who = (rj(MACHINE) or {}).get("editor_name") or "Editor"
            git("config", "user.name", who)
            git("config", "user.email", re.sub(r"[^a-z0-9]+", ".", who.lower()).strip(".") + "@studio.local")
        names = sorted({"/".join(x.split("/")[:2]) for x in staged})
        git("commit", "-m", (a[0] if a else "Update " + ", ".join(names)), "--", *staged, check=True)
    if not git("remote").stdout.strip():
        print("Saved on this computer. It is not connected to GitHub yet." if staged else "Nothing new to save.")
        return
    r = git("pull", "--rebase", "--autostash")
    if r.returncode:
        git("rebase", "--abort")
        die("Two people changed the same client notes. Nothing was lost. Ask Claude: 'combine my notes with the team's and save again'.")
    r = git("push")
    if r.returncode:
        die("Saved on this computer, but not sent to the team:\n" + r.stderr.strip())
    print("Shared with the team: " + ", ".join(names) if staged else "Nothing new to save. You have the team's latest.")


def cmd_update(_):
    v0 = open(f"{ROOT}/versions.env").read() + open(f"{ROOT}/tools/requirements.txt").read()
    for slug, _, w in workspaces():
        harvest(w)
    r = git("pull", "--rebase", "--autostash")
    if r.returncode:
        git("rebase", "--abort")
        die("Could not get the latest:\n" + r.stderr.strip())
    if v0 != open(f"{ROOT}/versions.env").read() + open(f"{ROOT}/tools/requirements.txt").read():
        subprocess.run(["bash", f"{ROOT}/install.sh", "--tools-only"], check=True)
    print("You have the team's latest. Clients refresh when you open them.")


def ver(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return (p.stdout or p.stderr).strip().splitlines()[0] if p.returncode == 0 else None
    except Exception:
        return None


def cmd_doctor(_):
    bad = 0

    def row(ok, what, fix="", must=True):
        nonlocal bad
        print(("  ok    " if ok else ("  FIX   " if must else "  note  ")) + what + ("" if ok or not fix else f"\n          {fix}"))
        bad += (not ok and must)
    mac = sys.platform == "darwin"
    print("Checking this computer\n")
    row(" " not in ROOT, f"studio folder: {ROOT}", "Move it to a path without spaces, such as ~/claude-video-studio")
    n = ver(["node", "-v"])
    row(bool(n) and int(n[1:].split(".")[0]) >= 22, f"Node {n or 'missing'}", "Run ./install.sh again")
    f = ver(["ffmpeg", "-version"])
    row(bool(f), f"ffmpeg {f.split()[2] if f else 'missing'}", "Run ./install.sh again")
    if f:
        e = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        row("libx264" in e, "ffmpeg can make H.264 video", "Install the full ffmpeg build")
    row(bool(shutil.which("ffprobe")), "ffprobe", "Run ./install.sh again")
    want = re.search(r"HYPERFRAMES_VERSION=(\S+)", open(f"{ROOT}/versions.env").read()).group(1)
    hv = ver(["hyperframes", "--version"])
    row(bool(hv) and want in hv, f"HyperFrames {hv or 'missing'} (team version {want})", "Run ./install.sh --tools-only")
    c = os.environ.get("CHROME")
    row(bool(c and os.path.exists(c)), "browser for rendering", "Run ./install.sh --tools-only")
    miss = []
    for m, pk in (("PIL", "pillow"), ("numpy", "numpy"), ("requests", "requests"), ("fontTools", "fonttools"), ("cv2", "opencv")):
        try:
            __import__(m)
        except ImportError:
            miss.append(pk)
    row(not miss, "Python tools" + (f" (missing {', '.join(miss)})" if miss else ""), "Run ./install.sh --tools-only")
    row(bool(shutil.which("yt-dlp")), "yt-dlp (downloads reference videos)", "Run ./install.sh --tools-only")
    row(bool(shutil.which("zsh")), "zsh", "On Windows: sudo apt-get install -y zsh")
    if mac:
        row(bool(shutil.which("swiftc")), "Apple developer tools (face finding)", "Run: xcode-select --install")
    row(bool(shutil.which("claude")), "Claude Code", "Run ./install.sh again")
    row(bool(shutil.which("git")), "git", "Run ./install.sh again")
    free = shutil.disk_usage(ROOT).free / 1e9
    row(free > 20, f"{free:.0f} GB free", "Video work needs 20 GB or more free. Clear some space before a long video.", must=free < 8)
    try:
        ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
        row(ram > 12, f"{ram:.0f} GB memory", "Rendering is slow under 16 GB. Close other apps while it runs.", must=False)
    except (ValueError, OSError):
        pass
    M = rj(MACHINE)
    row(bool(M.get("editor_name")), "set-up questions answered", "Run ./install.sh --questions")
    if M.get("transcriber") == "elevenlabs":
        sys.path.insert(0, f"{ROOT}/skills/creator-setup/scripts")
        import stt
        row(bool(stt.el_key(False)), "ElevenLabs key", "Add it yourself (guides/HELP.md says how), or switch to free: ./install.sh --questions")
    print("\n" + ("Everything needed is here." if not bad else f"{bad} thing(s) to fix before editing."))
    sys.exit(1 if bad else 0)


TEST_HTML = """<!doctype html><html><head><meta charset="utf-8"><script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>body{margin:0;background:#0B1220}#root{position:relative;width:1080px;height:1920px;overflow:hidden}#t{position:absolute;left:0;right:0;top:860px;text-align:center;font:800 96px Inter,sans-serif;color:#fff}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="2" data-width="1080" data-height="1920">
<div id="t" class="clip" data-start="0" data-duration="2" data-track-index="1"><span id="w" style="display:inline-block">It works</span></div></div>
<script>window.__timelines=window.__timelines||{};const tl=gsap.timeline({paused:true});tl.fromTo("#w",{y:60,scale:.9},{y:0,scale:1,duration:.6,ease:"power3.out"},0.1);tl.to("#w",{scale:1.06,duration:1.2,ease:"none"},0.75);window.__timelines["main"]=tl;</script></body></html>"""


def cmd_test(_):
    d = f"{ROOT}/.tools/test"
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    open(f"{d}/index.html", "w").write(TEST_HTML)
    print("Rendering a 2-second test video (the first one is slow)...", flush=True)
    r = subprocess.run(["hyperframes", "render", d, "-o", f"{d}/test.mp4"], capture_output=True, text=True)
    if not os.path.exists(f"{d}/test.mp4"):
        print((r.stdout + r.stderr)[-2500:])
        die("The test video did not render. Run: hyperframes doctor")
    p = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames", "-of", "csv=p=0", f"{d}/test.mp4"], text=True).strip()
    if not p.startswith("1080,1920"):
        die(f"The test video came out wrong ({p}).")
    print(f"It works: {d}/test.mp4")


def tool(name):
    def go(a):
        sys.exit(subprocess.run([sys.executable, f"{ROOT}/tools/{name}", *a]).returncode)
    return go


def main():
    a = sys.argv[1:]
    if not a:
        return cmd_menu()
    c, rest = a[0], a[1:]
    if c in ("help", "--help", "-h"):
        print(__doc__)
    elif c == "prepare":
        s, _, w = find(rest[0] if rest else "")
        prepare(s, w)
    elif c == "path":
        print(find(rest[0] if rest else "")[2])
    elif c == "build":
        if rest[:1] == ["--all"]:
            for s, _, w in workspaces():
                build(s, w)
        else:
            s, _, w = find(rest[0] if rest else "")
            build(s, w)
    elif c == "status":
        for s, _, w in ([find(rest[0])] if rest else workspaces()):
            show_status(s, w)
    else:
        f = {"new": cmd_new, "set": cmd_set, "video": cmd_video, "list": cmd_list, "session": cmd_session, "save": cmd_save, "update": cmd_update,
             "doctor": cmd_doctor, "test": cmd_test, "check-staged": cmd_check_staged, "study": tool("study_reference.py"),
             "qc": tool("qc_video.py"), "deliver": tool("deliver.py")}.get(c)
        if not f:
            die(f'Unknown command "{c}". Run ./studio help')
        f(rest)


if __name__ == "__main__":
    main()
