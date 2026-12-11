#!/usr/bin/env bash
# Build the release zip: dist/ForeverBoardBrawl-<version>.zip containing a top-level ForeverBoardBrawl/ folder with only the addon files.
# Usage: scripts/package.sh [version]   (default: the Version line in ForeverBoardBrawl.toc)
set -euo pipefail
cd "$(dirname "$0")/.."

version="${1:-$(sed -n 's/^## Version: *//p' ForeverBoardBrawl.toc | tr -d '\r')}"
version="${version#v}"
out="dist/ForeverBoardBrawl-${version}.zip"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT

mkdir -p "$stage/ForeverBoardBrawl"
cp ./*.lua LICENSE README.md CHANGELOG.md "$stage/ForeverBoardBrawl/"
cp -r Textures "$stage/ForeverBoardBrawl/Textures"
cp -r Sounds "$stage/ForeverBoardBrawl/Sounds"
sed "s/^## Version:.*/## Version: ${version}/" ForeverBoardBrawl.toc > "$stage/ForeverBoardBrawl/ForeverBoardBrawl.toc"

# every file the .toc lists must be in the package
while read -r line; do
	case "$line" in "##"*|"") continue ;; esac
	f="${line%$'\r'}"
	[ -f "$stage/ForeverBoardBrawl/$f" ] || { echo "missing from package: $f" >&2; exit 1; }
done < "$stage/ForeverBoardBrawl/ForeverBoardBrawl.toc"

mkdir -p dist
rm -f "$out"
(cd "$stage" && python3 -c "
import sys, zipfile, os
out = sys.argv[1]
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk('ForeverBoardBrawl'):
        for f in sorted(files):
            p = os.path.join(root, f)
            z.write(p, p)
" "$OLDPWD/$out")
echo "built $out"
python3 -c "import zipfile,sys; [print('  ', n) for n in sorted(zipfile.ZipFile(sys.argv[1]).namelist())]" "$out"
