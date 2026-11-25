"""V4 protocol order: each result the task manifest lists must come after its protocol.

For every path in `results:` the manifest's `protocol:` file must exist, and the first commit that
added it must be a proper ancestor of (and not committed later than) the first commit in BASE..HEAD
that added or changed the result. `kind: development-only` skips the check and says so.
Run: python scripts/verify/v4_protocol_order.py <task-id>   (exit 0 pass, 1 fail, 2 blocked)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vhelp  # noqa: E402  (also moves cwd to the project)
from vhelp import finish, git  # noqa: E402


def main():
    task = vhelp.task_arg(sys.argv[1:])
    m = vhelp.manifest(task)
    results = m.get("results") or []
    if not results:
        finish(ok=[f"ok task {task}: no results declared"])
    if str(m.get("kind", "")).strip() == "development-only":
        finish(ok=[f"ok task {task} is development-only: protocol order NOT checked for {len(results)} results"])
    b = vhelp.base()
    if not b:
        finish(blocked="no base commit: set VERIFY_BASE or create branch phase2")
    proto = m.get("protocol")
    if not proto:
        finish([(f"scripts/verify/tasks/{task}.yaml", f"{len(results)} results declared but no protocol (kind {m.get('kind', 'missing')})")])
    if not Path(proto).is_file():
        finish([(proto, "protocol file does not exist")])
    # --follow: the 25 Nov root move renamed every protocol; count from its original add, not the rename.
    # Newest first (--follow is unreliable with --reverse), so the oldest add is the last pair.
    adds = git("log", "--follow", "--diff-filter=A", "--format=%H %ct", "HEAD", "--", proto).stdout.split()[-2:]
    if not adds:
        finish([(proto, "protocol file is not committed")])
    p_sha, p_time = adds[0], int(adds[1])
    fails, ok = [], []
    for r in results:
        log = git("log", "--format=%H %ct", "--reverse", f"{b}..HEAD", "--", r).stdout.split()
        if not log:
            ok.append(f"{r}: not produced in {b[:7]}..HEAD, no order to check")
            continue
        r_sha, r_time = log[0], int(log[1])
        proper = p_sha != r_sha and git("merge-base", "--is-ancestor", p_sha, r_sha).returncode == 0
        if not proper:
            fails.append((r, f"first result commit {r_sha[:7]} is not after protocol commit {p_sha[:7]} ({proto})"))
        elif p_time > r_time:
            fails.append((r, f"protocol commit {p_sha[:7]} dated after first result commit {r_sha[:7]}"))
        else:
            ok.append(f"{r}: protocol {p_sha[:7]} precedes result {r_sha[:7]}")
    finish(fails, ok=[f"ok task {task}: no result committed before protocol {proto}"] + ok[:2])


if __name__ == "__main__":
    main()
