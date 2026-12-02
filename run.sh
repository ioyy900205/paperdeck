#!/usr/bin/env bash
# PaperDeck: one entry point. Evidence gate -> PPTX -> PDF/PNG -> QA.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PAPERDECK_PYTHON:-}"
if [[ -z "$PY" ]]; then
  if [[ -x "$ROOT/.venv/bin/python" ]]; then PY="$ROOT/.venv/bin/python"; else PY="$(command -v python3)"; fi
fi
PLANS="${PAPERDECK_PLAN_ROOT:-$ROOT/plans}"
# The PPTX names macOS fonts (PingFang SC / Arial) so Keynote/PowerPoint open it
# cleanly. On Linux, map them to metric-compatible Noto Sans CJK / Liberation Sans.
if [[ "$(uname)" == "Linux" && -z "${FONTCONFIG_FILE:-}" ]]; then
  export FONTCONFIG_FILE="$ROOT/tools/fontconfig_mac_fonts.xml"
fi

usage() {
  cat <<'HELP'
PaperDeck · Conclusion First × Evidence Driven

  ./run.sh --doctor          check Python packages, LibreOffice, fonts; list plans
  ./run.sh --check <slug>    evidence gate only (plans/<slug>.json vs the original PDF)
  ./run.sh <slug>            gate -> PPTX -> PDF/PNG -> QA   (output/<slug>/)
  ./run.sh --test            run the regression tests

Try it:  ./run.sh demo
A new paper needs plans/<slug>.json and reviews/<slug>.json first (docs/WORKFLOW.md).
HELP
}

slug_ok() {
  [[ "$1" =~ ^[a-zA-Z][a-zA-Z0-9_-]*$ ]] || { echo "ERROR: bad slug '$1'" >&2; exit 2; }
  [[ -f "$PLANS/$1.json" ]] || { echo "ERROR: no plan $PLANS/$1.json (see docs/WORKFLOW.md)" >&2; exit 4; }
}

cd "$ROOT"
case "${1:-}" in
  -h|--help|"") usage ;;
  --doctor)
    "$PY" -c "import pptx, pymupdf, PIL; print('python packages: ok')" \
      || { echo "ERROR: pip install -r requirements.txt" >&2; exit 3; }
    "$PY" -c "from render_deck import soffice; print('libreoffice:', soffice())"
    if command -v fc-match >/dev/null; then
      echo "PingFang SC -> $(fc-match 'PingFang SC')"; echo "Arial -> $(fc-match Arial)"
    fi
    echo "plans:"; find "$PLANS" -maxdepth 1 -name '*.json' -exec basename {} .json \; | sort | sed 's/^/  /' ;;
  --check)
    [[ $# -eq 2 ]] || { usage >&2; exit 2; }
    slug_ok "$2"
    "$PY" -c "
import sys; from deck_build import load_plan, check_document
r = check_document(load_plan(sys.argv[1]))
print(f\"PASS {r['paper']}: {r['rows_verified']} source rows, {r['quantified_metrics_verified']} headline metrics, {r['figures_verified']} original figures\")" "$2" ;;
  --test)
    "$PY" -m unittest discover -s tests -v ;;
  -*) usage >&2; exit 2 ;;
  *)
    [[ $# -eq 1 ]] || { usage >&2; exit 2; }
    slug_ok "$1"
    "$PY" deck_build.py "$1"
    "$PY" render_deck.py "$1"
    "$PY" deck_qa.py "$1"
    echo "Done: output/$1/  (look at page-01..04.png before sharing; QA does not judge design)" ;;
esac
