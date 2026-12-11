#!/usr/bin/env bash
# Sets up the Claude Video Studio on a Mac, or on Windows inside the Ubuntu window.
#   ./install.sh               everything: tools, questions, test
#   ./install.sh --tools-only  tools only (used by ./studio update)
#   ./install.sh --questions   only the questions
#   ./install.sh --yes         no questions at all (automatic tests)
set -u
STUDIO_HOME="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -n "$STUDIO_HOME" ] && [ -f "$STUDIO_HOME/versions.env" ] || { echo "Could not find the studio folder."; exit 1; }
cd "$STUDIO_HOME" || exit 1
MODE="${1:-all}"
T="$STUDIO_HOME/.tools"
OS="$(uname -s)"
say() { printf '\n%s\n' "$1"; }
stop() { printf '\nSTOPPED: %s\n' "$1"; exit 1; }
ask() { # ask VAR "question" "default"
  local a=""; printf '%s' "$2"; [ -n "$3" ] && printf ' [%s]' "$3"; printf ': '
  read -r a || a=""; eval "$1=\${a:-\$3}"
}
. ./versions.env

case "$STUDIO_HOME" in *" "*) stop "This folder has a space in its name: $STUDIO_HOME
Move it to your home folder and try again:
  mv \"$STUDIO_HOME\" ~/claude-video-studio && cd ~/claude-video-studio && ./install.sh";; esac
case "$OS" in
  Darwin) ;;
  Linux) case "$STUDIO_HOME" in /mnt/*) stop "This folder is on the Windows drive, where video work is very slow. In this window, run:
  cp -r \"$STUDIO_HOME\" ~/claude-video-studio && cd ~/claude-video-studio && ./install.sh";; esac;;
  *) stop "On Windows this runs inside Ubuntu. See the Windows steps in README.md.";;
esac
[ "$(id -u)" = 0 ] && [ "$MODE" != "--yes" ] && stop "Do not run this with sudo. Run it as yourself: ./install.sh"

questions() {
  say "A few questions about this computer. Press Enter to keep the answer in [brackets]."
  mkdir -p local
  old() { "$T/venv/bin/python3" - "$1" <<'P'
import json,sys
try: print(json.load(open("local/machine.json")).get(sys.argv[1],""))
except Exception: print("")
P
  }
  ask NAME "1. Your name" "$(old editor_name)"
  echo
  echo "2. To cut videos, Claude first writes down every word that is said."
  echo "   1 = on this computer: free and private"
  echo "   2 = ElevenLabs: the most exact, and it can tell several speakers apart. About \$0.22 per hour, needs an account"
  d=1; [ "$(old transcriber)" = elevenlabs ] && d=2
  ask STT "   Which one" "$d"
  echo
  ask SFX "3. Your sound-effects folder (Enter = use the ones that come with the studio)" "$(old sfx_dir)"
  ask MUS "4. Your music folder (Enter = none)" "$(old music_dir)"
  NAME="$NAME" STT="$STT" SFX="$SFX" MUS="$MUS" "$T/venv/bin/python3" - <<'P'
import json, os
p = "local/machine.json"
m = json.load(open(p)) if os.path.exists(p) else {}
e = os.environ
m["editor_name"] = e["NAME"].strip() or "Editor"
m["transcriber"] = "elevenlabs" if e["STT"].strip() == "2" else "local"
for k, v in (("sfx_dir", e["SFX"]), ("music_dir", e["MUS"])):
    v = os.path.expanduser(v.strip().strip("'\"").replace("\\ ", " "))
    if v and not os.path.isdir(v):
        print(f"   I could not find {v}, so I left it out. You can add it later with ./install.sh --questions")
        v = ""
    m[k] = v
json.dump(m, open(p, "w"), indent=2)
P
  if [ "$STT" = 2 ]; then
    echo
    echo "   Add your own ElevenLabs key (never paste it into Claude or send it to anyone):"
    echo "   elevenlabs.io > Developers > API Keys > create one with Speech to Text, then run this with your key in place of the dots:"
    if [ "$OS" = Darwin ]; then echo "     echo 'export ELEVENLABS_API_KEY=\"...\"' >> ~/.zshrc"; else echo "     echo 'export ELEVENLABS_API_KEY=\"...\"' >> ~/.bashrc"; fi
  fi
}

if [ "$MODE" = "--questions" ]; then
  [ -x "$T/venv/bin/python3" ] || stop "Run ./install.sh first."
  questions; echo; echo "Saved."; exit 0
fi

echo "Claude Video Studio"
echo "This takes 10 to 20 minutes and about 4 GB. You can leave it running."
mkdir -p "$T/bin" local
. tools/env.sh

say "1 of 6  Basic tools"
node_ok() { command -v node >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge "$NODE_MAJOR" ] 2>/dev/null; }
if [ "$OS" = Darwin ]; then
  xcode-select -p >/dev/null 2>&1 || { xcode-select --install 2>/dev/null; stop "A window from Apple just opened. Click Install, wait until it finishes, then run ./install.sh again."; }
  need=""
  node_ok || need="$need node"
  command -v ffmpeg >/dev/null || need="$need ffmpeg"
  command -v uv >/dev/null || need="$need uv"
  if [ -n "$need" ]; then
    command -v brew >/dev/null || stop "This Mac needs Homebrew first. Open https://brew.sh, copy the command there into this window (it asks for your Mac password), then run ./install.sh again."
    # shellcheck disable=SC2086
    brew install $need || stop "Homebrew could not install:$need. Fix what it says above, then run ./install.sh again."
  fi
else
  pk="ffmpeg zsh git curl ca-certificates unzip xz-utils fontconfig fonts-dejavu-core fonts-noto-color-emoji build-essential cmake libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 libcairo2"
  SUDO=sudo; [ "$(id -u)" = 0 ] && SUDO=""
  echo "Ubuntu may ask for the password you chose when you set it up. Nothing shows while you type: that is normal."
  $SUDO apt-get update -qq
  if apt-cache show libasound2t64 >/dev/null 2>&1; then pk="$pk libasound2t64"; else pk="$pk libasound2"; fi
  # shellcheck disable=SC2086
  $SUDO apt-get install -y -qq $pk >/dev/null || stop "Ubuntu could not install the basic tools. Run: sudo apt-get update   then ./install.sh again."
  if ! node_ok; then
    case "$(uname -m)" in x86_64) A=x64;; aarch64) A=arm64;; *) stop "This computer's processor ($(uname -m)) is not supported.";; esac
    F="$(curl -fsSL "https://nodejs.org/dist/latest-v$NODE_MAJOR.x/SHASUMS256.txt" | grep "linux-$A.tar.xz")" || stop "Could not reach nodejs.org. Check the internet connection."
    N="${F##* }"
    curl -fsSL "https://nodejs.org/dist/latest-v$NODE_MAJOR.x/$N" -o "$T/$N" || stop "Could not download Node."
    (cd "$T" && echo "$F" | sha256sum -c - >/dev/null) || stop "The Node download was damaged. Run ./install.sh again."
    mkdir -p "$T/node" && tar -xJf "$T/$N" -C "$T/node" --strip-components=1 || stop "Could not unpack Node."
  fi
  if ! command -v uv >/dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="$T/bin" UV_NO_MODIFY_PATH=1 sh >/dev/null 2>&1 || stop "Could not install uv. Check the internet connection."
  fi
fi
hash -r; node_ok || stop "Node $NODE_MAJOR or newer is needed (this computer has $(node -v 2>/dev/null || echo none))."
echo "      done"

say "2 of 6  Python tools"
[ -x "$T/venv/bin/python3" ] || uv venv -q --python "$PYTHON_VERSION" "$T/venv" || stop "Could not set up Python."
uv pip install -q --python "$T/venv/bin/python3" -r tools/requirements.txt || stop "Could not install the Python tools. Check the internet connection and run ./install.sh again."
if [ "$OS" = Linux ] && [ ! -s "$T/face_detection_yunet_2023mar.onnx" ]; then
  curl -fsSL "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx" -o "$T/yunet.part" 2>/dev/null \
    && [ "$(wc -c < "$T/yunet.part")" -gt 100000 ] && mv "$T/yunet.part" "$T/face_detection_yunet_2023mar.onnx"
fi
echo "      done"

say "3 of 6  HyperFrames (makes the graphics and the final video)"
if ! "$T/npm/bin/hyperframes" --version 2>/dev/null | grep -q "$HYPERFRAMES_VERSION"; then
  npm install -g --silent --no-fund --no-audit --prefix "$T/npm" "hyperframes@$HYPERFRAMES_VERSION" || stop "Could not install HyperFrames. Check the internet connection and run ./install.sh again."
fi
[ -d "$T/node-tools/node_modules/puppeteer-core" ] || npm install --silent --no-fund --no-audit --prefix "$T/node-tools" puppeteer-core >/dev/null || stop "Could not install the document tools."
. tools/env.sh; hash -r
hyperframes browser ensure >/dev/null 2>&1
c="$(hyperframes browser path 2>/dev/null | grep -E '^/' | tail -1)"
[ -n "$c" ] && [ -x "$c" ] || stop "The browser that renders videos did not download. Run: ./studio doctor"
printf '%s' "$c" > "$T/chrome-path"
. tools/env.sh
echo "      done"

say "4 of 6  Claude Code"
if command -v claude >/dev/null; then echo "      already here"; elif [ "$MODE" = "--yes" ]; then echo "      skipped"; else
  ask A "Claude Code is not on this computer. Install it now from claude.ai? (y/n)" "y"
  case "$A" in y|Y|yes) curl -fsSL https://claude.ai/install.sh | bash || stop "Claude Code did not install. See https://claude.com/claude-code"; hash -r;; *) echo "      Install it before you start: https://claude.com/claude-code";; esac
fi
[ -d .git ] && git config core.hooksPath .githooks
mkdir -p "$HOME/.local/bin" && ln -sfn "$STUDIO_HOME/studio" "$HOME/.local/bin/studio"
[ "$MODE" = "--tools-only" ] && { echo; echo "Tools are up to date."; exit 0; }

say "5 of 6  Questions"
if [ "$MODE" = "--yes" ]; then
  [ -f local/machine.json ] || printf '{\n  "editor_name": "Editor",\n  "transcriber": "local",\n  "sfx_dir": "",\n  "music_dir": ""\n}\n' > local/machine.json
  echo "      skipped"
else questions; fi

say "6 of 6  Test"
./studio test || stop "The test video did not work. Run ./studio doctor and send the result to the person who runs the studio."
clash=""
for d in "$HOME"/.claude/skills/*/setup/apply_profile.py; do [ -e "$d" ] && clash="yes"; done
if [ -n "$clash" ]; then
  say "NOTE: you already have your own editing styles in ~/.claude/skills. The studio uses each client's copy instead, so nothing needs to change."
fi
cat <<M

Ready.

Start here any time:
  cd "$STUDIO_HOME" && ./studio

Pick a client (or make one), then tell Claude what you want.
New to this? Read guides/START.md.
M
