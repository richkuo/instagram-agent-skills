#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
dest="${HOME}/.claude/skills"
if [[ "${1:-}" == "--project" ]]; then
  dest="$(pwd)/.claude/skills"
fi

command -v python3 >/dev/null || { echo "python3 is required (3.9 or newer)"; exit 1; }
python3 - <<'PY' || { echo "python3 3.9 or newer is required"; exit 1; }
import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)
PY

mkdir -p "$dest"
for dir in "$here"/skills/*/; do
  name="$(basename "$dir")"
  rm -rf "${dest:?}/$name"
  cp -R "$dir" "$dest/$name"
  echo "  installed $name"
done

python3 "$dest/_igkit/ig.py" init
python3 "$dest/_igkit/ig.py" doctor || true

cat <<MSG

Done. Skills are in $dest
The toolkit runs as:  python3 $dest/_igkit/ig.py --help
Tip: alias ig="python3 $dest/_igkit/ig.py"
MSG
