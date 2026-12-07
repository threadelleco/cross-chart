#!/usr/bin/env bash
# Builds the GitHub Pages version of Threadelle Cross Stitch into frontend/out/.
#
# The site has no server: the real Python backend (backend/app) runs inside the visitor's
# browser with Pyodide (see frontend/public/py/). This script gathers what that needs:
#   frontend/public/py/pyodide/   Pyodide runtime + only the Python packages the backend uses
#   frontend/public/py/app.zip    the backend code
#   frontend/public/py/manifest.json
# then runs a static Next.js export with the browser backend switched on.
#
# Usage: scripts/build-pages.sh [base-path]     (default /cross-chart, the repository name)
# Needs: bash, curl, tar (bzip2), python3 with pip, zip, Node.js 20+.
set -euo pipefail

BASE_PATH="${1-/cross-chart}"
PYODIDE_VERSION="314.0.8"
# Pure-Python wheels that Pyodide does not ship (pinned; reportlab 5 needs a newer Pillow).
EXTRA_WHEELS=(reportlab==4.4.10 pypdf==7.3.0 python-multipart==0.0.34 pydantic-settings==2.16.4 python-dotenv==1.2.4)
# Pyodide packages the backend imports (their dependencies are added from pyodide-lock.json).
PACKAGES=(numpy pillow pydantic sqlalchemy fastapi charset-normalizer)

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY_DIR="$ROOT/frontend/public/py"
CACHE="${PYODIDE_CACHE:-$ROOT/.cache/pyodide-$PYODIDE_VERSION}"

echo "== Pyodide $PYODIDE_VERSION"
if [ ! -f "$CACHE/pyodide/pyodide-lock.json" ]; then
  mkdir -p "$CACHE"
  curl -fsSL "https://github.com/pyodide/pyodide/releases/download/$PYODIDE_VERSION/pyodide-$PYODIDE_VERSION.tar.bz2" \
    | tar -xj -C "$CACHE"
fi

rm -rf "$PY_DIR/pyodide" "$PY_DIR/app.zip" "$PY_DIR/manifest.json"
mkdir -p "$PY_DIR/pyodide"
for f in pyodide.mjs pyodide.asm.mjs pyodide.asm.wasm python_stdlib.zip pyodide-lock.json; do
  cp "$CACHE/pyodide/$f" "$PY_DIR/pyodide/"
done

echo "== Python packages"
python3 - "$CACHE/pyodide" "$PY_DIR/pyodide" "${PACKAGES[@]}" <<'PY'
import json, shutil, sys
src, dest, *wanted = sys.argv[1:]
import re
canon = lambda n: re.sub(r"[-_.]+", "-", n).lower()
pkgs = {canon(k): v for k, v in json.load(open(f"{src}/pyodide-lock.json"))["packages"].items()}
seen, todo = set(), [canon(w) for w in wanted]
while todo:
    name = todo.pop()
    if name in seen:
        continue
    seen.add(name)
    todo.extend(canon(d) for d in pkgs[name]["depends"])
for name in sorted(seen):
    shutil.copy(f"{src}/{pkgs[name]['file_name']}", dest)
    print(" ", pkgs[name]["file_name"])
PY
python3 -m pip download --quiet --no-deps --only-binary=:all: -d "$PY_DIR/pyodide" "${EXTRA_WHEELS[@]}"

echo "== Backend code"
(cd "$ROOT/backend" && zip -qr "$PY_DIR/app.zip" app -x '*__pycache__*' '*.pyc')

VERSION="$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || date +%s)"
python3 - "$PY_DIR" "$VERSION" "${PACKAGES[@]}" <<'PY'
import json, os, sys
py_dir, version, *packages = sys.argv[1:]
wheels = sorted(f for f in os.listdir(f"{py_dir}/pyodide")
                if f.endswith(".whl") and f.split("-")[0].lower().replace("_", "-") in
                {"reportlab", "pypdf", "python-multipart", "pydantic-settings", "python-dotenv"})
json.dump({"version": version, "packages": packages, "wheels": wheels}, open(f"{py_dir}/manifest.json", "w"), indent=2)
print("  manifest:", wheels)
PY

echo "== Static site (base path '$BASE_PATH')"
cd "$ROOT/frontend"
[ -d node_modules ] || npm ci
NEXT_PUBLIC_BROWSER_BACKEND=1 NEXT_PUBLIC_BASE_PATH="$BASE_PATH" npx next build
touch out/.nojekyll
du -sh out out/py
echo "Done: frontend/out"
