#!/usr/bin/env bash
# Runs when Claude Code opens in this folder. Gives Claude the studio's tools and says which client this is.
STUDIO_HOME="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
D="${CLAUDE_PROJECT_DIR:-$PWD}"
[ -f "$D/client.json" ] && STUDIO_WORKSPACE="$D"
. "$STUDIO_HOME/tools/env.sh"
if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  for v in STUDIO_HOME PATH npm_config_prefix CHROME CHROME_PATH LESSON_DOC_BROWSER SPLIT_REEL_KIT STUDIO_WORKSPACE CREATOR_PROFILE_DIR CREATOR_SKILLS_DIR; do
    eval "x=\${$v:-}"; [ -n "$x" ] && printf 'export %s=%q\n' "$v" "$x" >> "$CLAUDE_ENV_FILE"
  done
fi
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) echo "STUDIO: this is Windows itself, not the Ubuntu window. The tools only run in Ubuntu (WSL). Tell the person to open Ubuntu and run: cd ~/claude-video-studio && ./studio"; exit 0;; esac
PY="$STUDIO_HOME/.tools/venv/bin/python3"
if [ ! -x "$PY" ]; then echo "STUDIO: not installed on this computer yet. Ask the person to run ./install.sh in $STUDIO_HOME first."; exit 0; fi
"$PY" "$STUDIO_HOME/tools/studio.py" session "$D" 2>/dev/null || true
