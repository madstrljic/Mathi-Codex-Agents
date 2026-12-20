"""Compare a reviewed contribution with a simulated merge. No checkout or ref changes."""

import argparse
import hashlib
import json
import os
import re
import subprocess


def git(*args):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(
        ["git", "-c", "core.fsmonitor=false", *args], env=env, check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout


def compare(base, head, new):
    for oid in (base, head, new):
        if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", oid):
            raise ValueError("Vollständige Commit-IDs erforderlich")
        if git("rev-parse", "--verify", oid + "^{commit}").decode().strip() != oid:
            raise ValueError("Ungültige Commit-ID")
    if git("merge-base", "--all", head, new).splitlines() != [base.encode()]:
        raise ValueError("Keine eindeutige gemeinsame Ausgangsbasis")

    def paths(end):
        return set(git("diff-tree", "-r", "--no-renames", "--no-commit-id", "--name-only",
                       "--ignore-submodules=none", "-z", base, end).split(b"\0")) - {b""}

    own = paths(head)
    if not own:
        raise ValueError("Leerer Beitrag")
    if own & paths(new):
        raise ValueError("Gemeinsame Pfade erfordern Integrationsprüfung")

    def delta(start, end):
        return git("diff", "--no-ext-diff", "--no-textconv", "--full-index", "--binary",
                   "--no-renames", "--ignore-submodules=none", start, end, "--")

    tree = git("merge-tree", "--write-tree", new, head).decode().strip()
    before, after = delta(base, head), delta(new, tree)
    return dict(basis=base, kopf=head, neue_basis=new, baum=tree,
                vorher=hashlib.sha256(before).hexdigest(),
                nachher=hashlib.sha256(after).hexdigest(),
                bytegleich=bool(before) and before == after, freigabe=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("basis", "kopf", "neue_basis"):
        parser.add_argument(name)
    args = parser.parse_args()
    try:
        result = compare(args.basis, args.kopf, args.neue_basis)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"Vergleich offen. {error}\n")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["bytegleich"] else 1)
