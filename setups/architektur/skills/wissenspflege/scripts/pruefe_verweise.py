"""Prüft lokale Markdown-Inline-Dateilinks im Git-Baum oder Index eines Zielprojekts."""

import argparse
import os
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


LINK = re.compile(
    r"""(?<!!)(?<!\\)\[(?:[^\[\]\\\n]|\\.|\[[^\[\]\n]*\])*\]\([ \t]*"""
    r"""(?:<([^<>\n]+)>|((?:[^()\s]|\([^()\s]*\))+))"""
    r"""(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^()\n]*\)))?[ \t]*\)"""
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", re.DOTALL)
FILE_MODES = {b"100644", b"100755"}


def git(repo, *args, data=None):
    env = os.environ | {"GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""}
    return subprocess.check_output(["git", "-C", repo, *args], input=data, env=env)


def snapshot(repo, revision, index):
    # Diff gegen den leeren Baum liefert ausschließlich Einträge des gewählten Stands.
    # --ita-invisible-in-index lässt nur wirklich zur Übernahme vorgemerkte Dateien zu.
    empty = git(repo, "hash-object", "-t", "tree", "--stdin", data=b"").decode().strip()
    options = ["--cached", "--ita-invisible-in-index", empty]
    stand = "Git-Index"
    if not index:
        obj = git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{}").decode().strip()
        tree = git(repo, "rev-parse", "--verify", obj + "^{tree}").decode().strip()
        stand = f"Git-Baum {tree}" if obj == tree else f"Git-Commit {obj}, Git-Baum {tree}"
        options = [empty, tree]
    raw = git(repo, "diff", "--raw", "--abbrev=64", "--no-renames", "--no-relative",
              "--no-ext-diff", "--ignore-submodules=none", "-z", *options, "--")
    fields = iter(raw.split(b"\0")[:-1])
    files = {}
    for metadata, path in zip(fields, fields):
        _, mode, _, oid, status = metadata.split()
        if status != b"A":
            raise ValueError("Stand enthält ungeklärte Git-Einträge")
        files[path.decode("utf-8", "surrogateescape")] = (mode, oid.decode())
    return stand, files


def links(text):
    fence = ""
    prose = []
    for line in text.splitlines():
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            prose.append("")
        elif marker:
            fence = marker[1]
            prose.append("")
        elif line.startswith(("    ", "\t")):
            prose.append("")
        else:
            prose.append(line)
    text = CODE.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), "\n".join(prose))
    for number, line in enumerate(text.splitlines(), 1):
        for link in LINK.finditer(line):
            yield number, link[1] or link[2]


def target_blob(files, owner, path):
    target = posixpath.dirname(owner)
    for segment in path.split("/"):
        if target in files:
            return None  # Eine Datei, ein Symlink oder Submodul ist kein Projektverzeichnis.
        target = posixpath.normpath(posixpath.join(target, segment))
    entry = files.get(target)
    if entry and entry[0] in FILE_MODES:
        return entry[1]
    return None


def check(repo, revision, index, archive):
    stand, files = snapshot(repo, revision, index)
    folder = posixpath.normpath(archive)
    prefix = "" if folder == "." else folder.rstrip("/") + "/"
    owners = sorted(path for path in files if path.startswith(prefix) and path.lower().endswith(".md"))
    if not owners:
        raise ValueError(f"{archive!r} enthält an diesem Stand keine Markdown-Akten")
    references = []
    print(f"{stand}, {len(owners)} Akten")
    for owner in owners:
        mode, oid = files[owner]
        if mode not in FILE_MODES:
            raise ValueError(f"Keine reguläre Git-Akte: {owner}")
        text = git(repo, "cat-file", "blob", oid).decode("utf-8-sig")
        for line, destination in links(text):
            uri = urlsplit(destination)
            path = unquote(uri.path)
            drive = re.match(r"^[A-Za-z]:", destination) or re.match(r"^[A-Za-z]:", path)
            if uri.scheme and uri.scheme != "file" and not drive:
                continue
            host = drive or uri.scheme == "file" or destination.startswith("//") or path.startswith("/") or "\\" in path
            if not host and not path:
                continue
            oid = None if host else target_blob(files, owner, path)
            references.append((owner, line, destination, oid))
    wanted = sorted({oid for _, _, _, oid in references if oid})
    result = git(repo, "cat-file", "--batch-check", data="".join(oid + "\n" for oid in wanted).encode())
    available = {line.split()[0].decode() for line in result.splitlines() if line.split()[1] == b"blob"}
    checked = len(references)
    missing = 0
    for owner, line, destination, oid in references:
        if oid not in available:
            missing += 1
            print(f"{owner}:{line}  {destination!r}  – kein portabler Dateibeleg")
    print(f"{checked - missing}/{checked} Inline-Dateiziele belegt, {missing} offen. "
          "Anker, externe Ziele, eingerückte Blöcke und andere Linkformen separat prüfen.")
    return int(bool(missing))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archiv", help="Aktenordner relativ zur Repositorywurzel")
    parser.add_argument("--repo", default=".", help="Zielrepository (Standard: aktuelles Verzeichnis)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--rev", default="HEAD", help="Git-Revision (Standard: HEAD)")
    group.add_argument("--index", action="store_true", help="zur Übernahme vorgemerkte Dateiinhalte")
    args = parser.parse_args()
    try:
        sys.exit(check(args.repo, args.rev, args.index, args.archiv))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Prüfung unvollständig: {error}", file=sys.stderr)
        sys.exit(2)
