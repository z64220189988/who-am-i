#!/bin/sh
# who-am-i installer for macOS / Linux. Run again any time to update.
#   curl -fsSL https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.sh | sh
set -e

REPO="z64220189988/who-am-i"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "Downloading who-am-i..."
curl -fsSL "https://github.com/$REPO/archive/refs/heads/main.tar.gz" | tar -xz -C "$TMP"
SRC="$TMP/who-am-i-main/skills"

install_to() {
  mkdir -p "$1"
  for s in who-am-i who-am-i-sync; do
    rm -rf "$1/$s"
    cp -R "$SRC/$s" "$1/$s"
  done
  echo "  installed to $1"
}

# ~/.agents/skills is read by Codex CLI, Gemini CLI, GitHub Copilot CLI and Cursor
install_to "$HOME/.agents/skills"
# Claude Code (Cursor reads this one too)
if [ -d "$HOME/.claude" ]; then install_to "$HOME/.claude/skills"; fi
# Google Antigravity
if [ -d "$HOME/.gemini/antigravity" ] || [ -d "$HOME/.gemini/antigravity-cli" ]; then install_to "$HOME/.gemini/config/skills"; fi

if ! command -v python3 >/dev/null 2>&1; then
  echo
  echo "Python 3 was not found. Install it first (macOS: brew install python, or xcode-select --install)."
fi

echo
echo "Done. Open your AI assistant and type /who-am-i  (in Codex: \$who-am-i)"
