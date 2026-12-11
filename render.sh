#!/bin/sh
# Render a Markdown file using this checkout's writer-md renderer.
set -eu

if [ "$#" -eq 1 ] && { [ "$1" = "--help" ] || [ "$1" = "-h" ]; }; then
    echo "Usage: $0 <markdown-file>"
    exit 0
fi
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <markdown-file>" >&2
    exit 1
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec uv run --project "$script_dir" python -c '
import sys
from pathlib import Path
from writer_md import render

try:
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
except (OSError, UnicodeError) as exc:
    sys.exit(f"Cannot read {sys.argv[1]}: {exc}")
print(render(text), end="")
' "$1"
