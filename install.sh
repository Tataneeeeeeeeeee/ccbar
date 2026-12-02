#!/bin/sh
# ccbar installer: curl -fsSL https://raw.githubusercontent.com/Tataneeeeeeeeeee/ccbar/main/install.sh | sh
#
# Environment overrides:
#   CCBAR_PREFIX   install prefix (default: ~/.local) -> $PREFIX/share/ccbar + $PREFIX/bin/ccbar
#   CCBAR_REF      git branch, tag or commit to install (default: main)
#   CCBAR_REPO     GitHub repository to install from (default: Tataneeeeeeeeeee/ccbar)
set -eu

REPO="${CCBAR_REPO:-Tataneeeeeeeeeee/ccbar}"
REF="${CCBAR_REF:-main}"
PREFIX="${CCBAR_PREFIX:-$HOME/.local}"
SHARE="$PREFIX/share/ccbar"
BIN="$PREFIX/bin"
URL="https://raw.githubusercontent.com/$REPO/$REF/ccbar.py"

say() { printf '%s\n' "$*"; }
fail() { printf 'ccbar: %s\n' "$*" >&2; exit 1; }

command -v python3 >/dev/null 2>&1 || fail "python3 is required"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' || fail "Python 3.8 or newer is required"
command -v curl >/dev/null 2>&1 || fail "curl is required"

mkdir -p "$SHARE" "$BIN"
tmp="$SHARE/ccbar.py.download"
curl -fsSL "$URL" -o "$tmp" || fail "download failed: $URL"
python3 -m py_compile "$tmp" 2>/dev/null || { rm -f "$tmp"; fail "downloaded file is not valid Python"; }
rm -rf "$SHARE/__pycache__"
mv "$tmp" "$SHARE/ccbar.py"
chmod +x "$SHARE/ccbar.py"
ln -sf "$SHARE/ccbar.py" "$BIN/ccbar"

say "✓ ccbar $(python3 "$SHARE/ccbar.py" --version | cut -d' ' -f2) installed to $BIN/ccbar"
case ":$PATH:" in
  *":$BIN:"*) ;;
  *) say "  $BIN is not on your PATH. Add it, e.g.: export PATH=\"$BIN:\$PATH\"" ;;
esac
say ""
say "Next steps:"
say "  ccbar install   # use ccbar as Claude Code's status line"
say "  ccbar           # open the editor"
