# Sourced by ./studio, install.sh and the Claude session hook. Puts the studio's own tools first on PATH.
# Works in bash 3.2+ (Mac) and bash on Windows (WSL). Set STUDIO_HOME before sourcing.
export STUDIO_HOME
_T="$STUDIO_HOME/.tools"
PATH="$_T/venv/bin:$_T/node/bin:$_T/npm/bin:$_T/bin:$HOME/.local/bin:$PATH"
case "$(uname -s)" in Linux) PATH="$STUDIO_HOME/tools/linux-bin:$PATH";; esac
for _b in /opt/homebrew/bin /usr/local/bin; do case ":$PATH:" in *":$_b:"*) ;; *) [ -d "$_b" ] && PATH="$PATH:$_b";; esac; done
export PATH
if [ -x "$_T/npm/bin/hyperframes" ]; then npm_config_prefix="$_T/npm"; export npm_config_prefix; fi
if [ -s "$_T/chrome-path" ]; then
  _c="$(cat "$_T/chrome-path")"
  if [ -x "$_c" ]; then CHROME="${CHROME:-$_c}"; CHROME_PATH="${CHROME_PATH:-$_c}"; LESSON_DOC_BROWSER="${LESSON_DOC_BROWSER:-$_c}"; export CHROME CHROME_PATH LESSON_DOC_BROWSER; fi
fi
SPLIT_REEL_KIT="${SPLIT_REEL_KIT:-$_T/split-reel-kit}"; export SPLIT_REEL_KIT
if [ -n "${STUDIO_WORKSPACE:-}" ]; then
  CREATOR_PROFILE_DIR="$STUDIO_WORKSPACE/.studio/profile"; CREATOR_SKILLS_DIR="$STUDIO_WORKSPACE/.claude/skills"
  export STUDIO_WORKSPACE CREATOR_PROFILE_DIR CREATOR_SKILLS_DIR
fi
