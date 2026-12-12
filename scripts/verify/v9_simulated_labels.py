"""V9 SIMULATED labels: changed documents with a table or figure must say SIMULATED, and changed
images in docs/figures/, results/figs/ or proposal/figures/ must come from a shahid/ script that
contains SIMULATED. docs/process/ and docs/phase2/ (internal notes) are exempt.
Run: python scripts/verify/v9_simulated_labels.py [task-id]   (exit 0 pass, 1 fail, 2 blocked)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vhelp  # noqa: E402  (also moves cwd to the project)
from vhelp import finish  # noqa: E402

TABLE = re.compile(r"^\s*\|.*\|\s*$|\\begin\{table", re.M)
FIGURE = re.compile(r"!\[[^\]]*\]\(|\\includegraphics")
LABEL = re.compile(r"\bSIMULATED\b")


def producers(name):
    """shahid/ scripts that name the image file (its file name, else its stem as a quoted string); only if none
    does, video/ scripts (the console figure, 29 Nov), then scripts/paper_*.py (robust_balance.pdf, 12 Dec), so a shahid/ producer can never borrow a video/ label."""
    stem = re.compile(r"[\"']" + re.escape(Path(name).stem) + r"[\"'.]")
    for files in (sorted(Path("shahid").rglob("*.py")), sorted(Path("video").glob("*.py")),
                  sorted(Path("scripts").glob("paper_*.py"))):
        srcs = [(p, p.read_text(encoding="utf8", errors="ignore")) for p in files]
        hits = [(p, s) for p, s in srcs if name in s] or [(p, s) for p, s in srcs if stem.search(s)]
        if hits:
            return hits
    return []


def main():
    b = vhelp.base()
    if not b:
        finish(blocked="no base commit: set VERIFY_BASE or create branch phase2")
    live = [p for s, p in vhelp.changed(b) if s != "D" and not p.startswith(vhelp.EXEMPT_DOCS)]
    fails, n_docs, n_img = [], 0, 0
    for p in live:
        if p.endswith((".md", ".tex")):
            text = Path(p).read_text(encoding="utf8", errors="ignore")
            kind = "table" if TABLE.search(text) else "figure" if FIGURE.search(text) else None
            if kind:
                n_docs += 1
                if not LABEL.search(text):
                    fails.append((p, f"has a {kind} but never says SIMULATED"))
        elif Path(p).suffix.lower() in vhelp.IMAGE and p.startswith(vhelp.FIG_DIRS):
            n_img += 1
            prod = producers(Path(p).name)
            if not prod:
                fails.append((p, "no script in shahid/, video/ or scripts/paper_*.py names this image"))
            elif not any(LABEL.search(s) for _, s in prod):
                fails.append((p, f"producing script {prod[0][0].as_posix()} has no SIMULATED label"))
    finish(fails, ok=[f"ok {n_docs} changed docs with tables/figures say SIMULATED; {n_img} changed images labelled"])


if __name__ == "__main__":
    main()
