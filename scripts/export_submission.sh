#!/usr/bin/env bash
# Design only: lists the files a judge-facing repository would contain, from an explicit whitelist of
# tracked files. It never creates a repository, a remote or a commit, and never copies anything: the team
# lead decides how and when the export happens.
#   bash scripts/export_submission.sh --dry-run          list files (one per line), then a summary
#   bash scripts/export_submission.sh --dry-run --excluded   list the tracked files that are left out
# Whitelist: code, tests, configs, results, dataset, models, README, LICENSE, public docs, protocols.
# Left out: docs/phase2/, docs/process/ (except protocols/ and LOST_HISTORY.md, which a judge needs to
# read the honesty notes), docs/PHASE2_*.md, .claude/, CLAUDE.md.
set -u
[ "${1:-}" = "--dry-run" ] || { echo "usage: $0 --dry-run [--excluded]  (only a dry run exists; nothing is created)" >&2; exit 2; }
SHOW_EXCLUDED=0; [ "${2:-}" = "--excluded" ] && SHOW_EXCLUDED=1
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 2

# prefixes (a trailing slash means a folder) and exact files that may be exported
ALLOW=(
  shahid/ ui/ .streamlit/ tests/ configs/ results/ dataset/ models/ notebooks/ video/ proposal/ scripts/ .github/ docs/ LICENSES/
  README.md LICENSE REUSE.toml pyproject.toml requirements.txt requirements-dev.txt requirements.lock
  requirements-ui.lock SHAHID_Phase1_Proposal.pdf .gitignore .gitattributes
)
# denied even when under an allowed prefix (checked first)
DENY=(
  docs/phase2/ docs/process/ docs/PHASE2_ .claude/ CLAUDE.md
)
# re-allowed inside a denied prefix
KEEP=( docs/process/protocols/ docs/process/LOST_HISTORY.md )

starts() { case "$1" in "$2"*) return 0 ;; esac; return 1; }
inc=(); exc=()
while IFS= read -r f; do
  ok=0
  for a in "${ALLOW[@]}"; do if [ "$f" = "$a" ] || { [[ "$a" == */ ]] && starts "$f" "$a"; }; then ok=1; break; fi; done
  if [ $ok = 1 ]; then
    for d in "${DENY[@]}"; do
      if starts "$f" "$d" || [ "$f" = "$d" ]; then
        ok=0
        for k in "${KEEP[@]}"; do starts "$f" "$k" && ok=1; done
        break
      fi
    done
  fi
  if [ $ok = 1 ]; then inc+=("$f"); else exc+=("$f"); fi
done < <(git ls-files)

if [ $SHOW_EXCLUDED = 1 ]; then printf '%s\n' "${exc[@]}"; else printf '%s\n' "${inc[@]}"; fi
bytes=0; for f in "${inc[@]}"; do [ -f "$f" ] && bytes=$((bytes + $(wc -c < "$f"))); done
echo "# dry run: ${#inc[@]} files would be exported ($((bytes / 1048576)) MB on disk), ${#exc[@]} tracked files left out" >&2
echo "# nothing was created, copied or committed" >&2
