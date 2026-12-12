#!/usr/bin/env bash
# Judge-facing clean export (decision D8): a whitelist of tracked files, listed or built into a local folder.
#   bash scripts/export_submission.sh --dry-run               list the files that would be exported, then a summary
#   bash scripts/export_submission.sh --dry-run --excluded    list the tracked files that are left out
#   bash scripts/export_submission.sh --build <dir>           copy them (content of HEAD, not the working tree)
#                                                             into <dir> and make ONE commit there
# --build creates a local repository in <dir> only. It never creates or adds a remote, never pushes, and never
# touches this repository's branches or tags; the team lead decides whether and when the result is published.
# In the export (and only there) the build also: drops the rows of docs/README.md that link to left-out files,
# writes scripts/verify/level4_baseline.txt (every commit cited by the ledger or a stamp: none resolves in a
# one-commit repository), adds one line to READ_ME_FIRST.md, and prints the markdown links that still point to a
# left-out path (it exits 1 if there is any).
# Whitelist: code, tests, configs, results, dataset, models, web demo, 3D stage, finished PDFs, TEAM, README, READ_ME_FIRST, LICENSE, report
# sources, schemas, public docs, protocols.
# Left out: docs/phase2/, docs/process/ (except the scientific records judge documents cite: protocols/,
# LOST_HISTORY.md, findings/, decisions/, checkpoints/, people_study/, business_sources.md, the CP10 candidates list
# phase2_candidates.md and the restamp record reviews/T04_compare.md), docs/PHASE2_*.md, .claude/, CLAUDE.md, the task
# contracts in scripts/verify/tasks/ (except README.md and baseline.yaml, which the CI workflow runs), the
# two strategy PDFs at the root. Dated records and protocols may still name a left-out planning file in plain text;
# the export's READ_ME_FIRST says so (step 3).
set -u
usage() { echo "usage: $0 --dry-run [--excluded] | --build <dir>" >&2; exit 2; }
MODE="${1:-}"
case "$MODE" in
  --dry-run) SHOW_EXCLUDED=0; [ "${2:-}" = "--excluded" ] && SHOW_EXCLUDED=1 ;;
  --build) [ -n "${2:-}" ] || usage; OUT="$2" ;;
  *) usage ;;
esac
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 2

# prefixes (a trailing slash means a folder) and exact files that may be exported
ALLOW=(
  shahid/ ui/ .streamlit/ tests/ configs/ results/ dataset/ models/ notebooks/ video/ proposal/ scripts/ .github/ docs/ LICENSES/
  report/ schemas/ web/ submission/ stage/
  TEAM.md README.md READ_ME_FIRST.md CHANGELOG.md LICENSE REUSE.toml pyproject.toml requirements.txt requirements-dev.txt requirements.lock
  requirements-ui.lock SHAHID_Phase1_Proposal.pdf .gitignore .gitattributes
)
# denied even when under an allowed prefix (checked first)
DENY=(
  docs/phase2/ docs/process/ docs/PHASE2_ .claude/ CLAUDE.md scripts/verify/tasks/
)
# re-allowed inside a denied prefix
KEEP=( docs/process/protocols/ docs/process/LOST_HISTORY.md docs/process/findings/ docs/process/decisions/
       docs/process/checkpoints/ docs/process/people_study/ docs/process/business_sources.md
       docs/process/phase2_candidates.md docs/process/reviews/T04_compare.md
       scripts/verify/tasks/README.md scripts/verify/tasks/baseline.yaml )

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
done < <(git -c core.quotepath=false ls-tree -r --name-only HEAD)

if [ "$MODE" = "--dry-run" ]; then
  if [ $SHOW_EXCLUDED = 1 ]; then printf '%s\n' "${exc[@]}"; else printf '%s\n' "${inc[@]}"; fi
  bytes=0; for f in "${inc[@]}"; do [ -f "$f" ] && bytes=$((bytes + $(wc -c < "$f"))); done
  echo "# dry run: ${#inc[@]} files would be exported ($((bytes / 1048576)) MB on disk), ${#exc[@]} tracked files left out" >&2
  echo "# nothing was created, copied or committed" >&2
  exit 0
fi

# ---- build ----
if [ -e "$OUT" ] && [ -n "$(ls -A "$OUT" 2>/dev/null)" ]; then echo "refusing: $OUT exists and is not empty" >&2; exit 2; fi
mkdir -p "$OUT" || exit 2
OUT="$(cd "$OUT" && pwd)"
SRC_COMMIT="$(git rev-parse --short=12 HEAD)"
IDX="$OUT.index.tmp"
# content comes from the HEAD tree through a private index file, never from the working tree
GIT_INDEX_FILE="$IDX" git read-tree HEAD || exit 1
printf '%s\n' "${inc[@]}" | GIT_INDEX_FILE="$IDX" git checkout-index --stdin --prefix="$OUT/" || exit 1
rm -f "$IDX"
cd "$OUT" || exit 1

PY="${SHAHID_PY:-${QUICKSTART_PY:-python}}"
# shortcut: the exported tree is the only place a left-out path can be named, so "left out" = in $exc
is_left_out() { local p="$1" e; for e in "${exc[@]}"; do [ "$e" = "$p" ] && return 0; case "$e" in "$p"/*) [ ! -e "$p" ] && return 0 ;; esac; done; return 1; }

# 1. drop the rows of docs/README.md whose link points to a left-out file or folder
awk '/^\| \[/ && (/\]\(phase2\// || /\]\(PHASE2_/ || /\]\(process\// && !/\]\(process\/(protocols\/|LOST_HISTORY|findings\/|decisions\/|checkpoints\/|people_study\/|business_sources|phase2_candidates)/)  {next} {print}' docs/README.md > docs/README.md.new \
  && mv docs/README.md.new docs/README.md

# 2. LEVEL 4 baseline: every cited commit (none resolves in a one-commit repository), generated
PYTHONPATH=. "$PY" -c "
from shahid import commits
hs = sorted(set(commits.ledger_hashes()) | set(commits.stamp_hashes()))
open('scripts/verify/level4_baseline.txt', 'w', encoding='utf8', newline='\n').write('\n'.join(hs) + '\n')
print('baseline:', len(hs), 'cited commits')" || { echo "baseline generation failed" >&2; exit 1; }

# 3. two lines in READ_ME_FIRST.md
printf '\n> Cited commits (ledger rows, result stamps) resolve only in the development repository, which the team can show on request; here `check_numbers` LEVEL 4 uses `scripts/verify/level4_baseline.txt`.\n' >> READ_ME_FIRST.md
printf '\n> Registered protocols and dated records keep their original text, so a few of them name internal planning files (under `docs/phase2/` or `docs/process/`) that this export leaves out; those stay in the development repository and can be shown on request.\n' >> READ_ME_FIRST.md

# 4. markdown links in the export that point to a path that exists in the source but not here
bad=0
while IFS= read -r md; do
  dir="$(dirname "$md")"
  while IFS= read -r t; do
    t="${t%%#*}"; t="${t%% *}"
    case "$t" in ""|http*|mailto:*|/*) continue ;; esac
    p="$(realpath -m --relative-to="$OUT" "$dir/$t" 2>/dev/null)" || continue
    p="${p%/}"
    if [ ! -e "$OUT/$p" ] && is_left_out "$p"; then echo "LEFT-OUT LINK $md -> $p"; bad=1; fi
  done < <(grep -o ']([^)]*)' "$md" | sed 's/^](//; s/)$//')
done < <(find . -name '*.md' -not -path './.git/*' -not -path './dataset/*' | sed 's|^\./||')

git init -q . || exit 1
git add -A && git -c user.name="SHAHID export" -c user.email="export@invalid" commit -q \
  -m "SHAHID Phase 2 judge export of development commit $SRC_COMMIT (SIMULATED; one commit, history stays in the development repository)" || exit 1
echo "# built $OUT: $(git ls-files | wc -l) files, one commit, no remote" >&2
exit $bad
