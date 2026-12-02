#!/bin/sh
# Point the AUR and Homebrew packages at a released version: packaging/update.sh 1.6.0
# Downloads the tag's tarball, writes its version and sha256 into packaging/aur/PKGBUILD and
# packaging/homebrew/ccbar.rb, and regenerates packaging/aur/.SRCINFO when makepkg is there.
set -eu

version="${1:?usage: packaging/update.sh VERSION}"
version="${version#v}"
repo="${CCBAR_REPO:-Tataneeeeeeeeeee/ccbar}"
here="$(cd "$(dirname "$0")" && pwd)"
url="https://github.com/$repo/archive/refs/tags/v$version.tar.gz"

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
curl -fsSL "$url" -o "$tmp" || { echo "packaging: cannot download $url (is v$version released?)" >&2; exit 1; }
if command -v sha256sum >/dev/null 2>&1; then
  sum="$(sha256sum "$tmp" | cut -d' ' -f1)"
else
  sum="$(shasum -a 256 "$tmp" | cut -d' ' -f1)"
fi

pkgbuild="$here/aur/PKGBUILD"
sed -i.bak -e "s/^pkgver=.*/pkgver=$version/" -e "s/^pkgrel=.*/pkgrel=1/" \
  -e "s/^sha256sums=.*/sha256sums=('$sum')/" "$pkgbuild"
formula="$here/homebrew/ccbar.rb"
sed -i.bak -e "s|^  url \".*\"|  url \"$url\"|" -e "s/^  sha256 \".*\"/  sha256 \"$sum\"/" "$formula"
rm -f "$pkgbuild.bak" "$formula.bak"

if command -v makepkg >/dev/null 2>&1; then
  (cd "$here/aur" && makepkg --printsrcinfo > .SRCINFO)
fi
echo "packages now point at v$version ($sum)"
