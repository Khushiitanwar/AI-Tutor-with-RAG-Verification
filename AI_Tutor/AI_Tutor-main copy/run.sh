#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

# Use a project-local home so Streamlit can write ~/.streamlit/ (machine id, etc.)
# without requiring access to the real home directory (fixes PermissionError in some environments).
export HOME="$ROOT/.streamlit_home"
mkdir -p "$HOME/.streamlit"

exec streamlit run app.py "$@"
