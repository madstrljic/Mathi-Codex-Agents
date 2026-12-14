"""Prüft eine gebundene Skillquelle lesend. Ein Kandidat ist noch keine Freigabe."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import herkunft as source
from check_catalog import read_toml, require, skill_calls, user_invoked


def public_git(directory, *args):
    """Öffentliches HTTPS ohne Nutzerkonfiguration oder Checkout, im eigenen leeren Verzeichnis."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               GIT_ALLOW_PROTOCOL="https", GIT_NO_REPLACE_OBJECTS="1")
    if os.environ.get("GIT_ALLOW_PROTOCOL"):
        require("https" in os.environ["GIT_ALLOW_PROTOCOL"].split(":"), "HTTPS ist hier nicht freigegeben")
    run = subprocess.run(["git", "-c", "credential.helper=", "-c", "http.followRedirects=false",
                          "-c", "core.hooksPath=" + str(directory / "keine-hooks"), *args],
                         cwd=directory, env=env, capture_output=True, timeout=180)
    require(run.returncode == 0, f"Öffentliche Abfrage fehlgeschlagen: git {args[0]} ({run.returncode})")
    return run.stdout.decode("utf-8").strip()


def head(directory, url):
    require(re.fullmatch(r"https://github\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+", url),
            "Nur die geprüfte öffentliche GitHub-Quelle ist für den Tageslauf vorgesehen")
    public_git(directory, "init", "--quiet", "--bare", "--template=")
    reply = public_git(directory, "ls-remote", "--exit-code", "--", url, "HEAD")
    match = re.fullmatch(r"([0-9a-f]{40})\tHEAD", reply)
    require(match, "Kein eindeutiger Quellstand")
    return match[1]


def inspect_target(directory, repo, target, origin, stock, mapping):
    old = stock["commit"]
    before = source.tree(repo, old)
    after = source.tree(repo, target)
    require(source.originals(repo, old, origin["auswahl"]) == stock["dateien"],
            "Der Quellbaum am bisherigen Commit stimmt nicht mit dem Bestand überein")
    changes = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
    selected = source.originals(repo, target, origin["auswahl"])
    files = [p for p in changes if p in stock["dateien"] or p in selected]
    included = set(files)
    risks, affected = [], {}
    ancestor = source.git(repo, "rev-list", "-1", target, "--not", old).strip()
    if not ancestor or source.git(repo, "rev-list", "-1", old, "--not", target).strip():
        risks.append("Kein belegter Nachfolger des bisherigen Commits")
    known = {PurePosixPath(folder).name for folder in mapping}
    folders = [PurePosixPath(p).parent.name for p in selected if p.endswith("/SKILL.md")]
    if len(set(folders)) != len(folders):
        risks.append("Mehrdeutige Skillnamen")
    for path in files:
        prior, new = stock["dateien"].get(path), selected.get(path)
        owners = [folder for folder in mapping if path.startswith(folder + "/")]
        owner = max(owners, key=len) if owners else None
        if owner:
            affected[owner] = mapping[owner]["einsatz"]
        if path == origin["lizenzdatei"]:
            risks.append("Lizenz geändert")
        if not new:
            risks.append(f"Datei entfällt: {path}")
            continue
        if (prior and prior["modus"] != new["modus"]) or (not prior and new["modus"] == "100755"):
            risks.append(f"Dateimodus geändert: {path}")
        if path == origin["plugin"]:
            previous = json.loads((directory / path).read_bytes())
            plugin = json.loads(source.git(repo, "cat-file", "blob", new["blob"]))
            # Nur die Versionsangabe allein verlangt noch keinen Eingriff in die Zuordnung.
            for obj in (previous, plugin):
                obj.pop("version", None)
            if previous != plugin:
                risks.append(f"Pluginvertrag oder Auswahl geändert: {path}")
        elif path.endswith(".md"):
            if not prior:
                risks.append(f"Neue Datei mit ungeprüftem Vertrag: {path}")
                continue
            left = (directory / path).read_text(encoding="utf-8")
            right = source.git(repo, "cat-file", "blob", new["blob"]).decode("utf-8")
            if path.endswith("/SKILL.md") and user_invoked(left) != user_invoked(right):
                risks.append(f"Aufrufrecht geändert: {path}")
            names = known | set(re.findall(r"[a-z][a-z0-9-]*", left + "\n" + right))
            if skill_calls(left, names) != skill_calls(right, names):
                risks.append(f"Folgeaufruf geändert: {path}")
        elif path != origin["lizenzdatei"]:
            risks.append(f"Geändertes Hilfsmittel oder Datenformat: {path}")
    return {"status": "entscheidung" if risks else "pruefen", "gruende": risks,
            "auswahl": files, "weitere_pfade": [p for p in changes if p not in included],
            "betroffen": affected}


def check(args):
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.name), "Ungültiger Quellenname")
    directory = source.guard(source.ROOT / "upstream" / args.name)
    stock = source.read_stock(directory)
    origin = read_toml(source.guard(directory / "herkunft.toml"))
    require(stock and stock["url"] == origin["url"], "Quellenbindung weicht ab")
    if args.erwartete_url is not None:
        require(origin["url"] == args.erwartete_url, "Quelle weicht vom autorisierten Auftrag ab")
    base = source.git(source.ROOT, "rev-parse", "HEAD").decode().strip()
    branch = source.git(source.ROOT, "branch", "--show-current").decode().strip()
    require(branch and (not args.zweig or args.zweig == branch), "Falscher oder gelöster Katalogbranch")
    require(not args.basis or args.basis == base, "Katalogbasis hat sich geändert")
    require(not source.git(source.ROOT, "status", "--porcelain", "--untracked-files=normal"),
            "Lokale Änderungen im Katalog, Basis zuerst klären")
    mapping = source.verify(directory)
    with contextlib.redirect_stdout(io.StringIO()):
        source.index_modes(directory, False)
    result = {"quelle": args.name, "url": origin["url"], "alt": stock["commit"],
              "basis": base, "zweig": branch}
    require(bool(args.quelle) == bool(args.commit), "--quelle und --commit nur gemeinsam angeben")
    with tempfile.TemporaryDirectory(prefix="skillquelle-") as tmp:
        if args.quelle:
            repo = args.quelle.resolve(strict=True)
            require(repo.is_dir(), "Lokale Quelle fehlt")
            target = args.commit
            require(re.fullmatch("[0-9a-f]{40}", target), "Ungültige Quell-ID")
            require(source.git(repo, "rev-parse", "--verify", target + "^{commit}").decode().strip() == target,
                    "Unbekannter Quellstand")
        else:
            repo = Path(tmp)
            target = head(repo, origin["url"])
            if stock["commit"] != target:
                public_git(repo, "fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
                           "--", origin["url"], target, stock["commit"])
        result["neu"] = target
        if target == stock["commit"]:
            result["status"] = "unveraendert"
        else:
            result.update(inspect_target(directory, repo, target, origin, stock, mapping))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--zweig", help="Erwarteter lokaler Katalogbranch")
    parser.add_argument("--erwartete-url", help="Unabhängige Quellenbindung aus dem Auftrag")
    parser.add_argument("--basis", help="Erwartete vollständige Katalog-ID")
    parser.add_argument("--quelle", type=Path, help="Vorhandener lokaler Quellklon zur Wiederholung")
    parser.add_argument("--commit", help="Festgehaltener Zielcommit im lokalen Quellklon")
    args = parser.parse_args()
    try:
        result = check(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        result = {"status": "fehler", "grund": str(error)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"unveraendert": 0, "pruefen": 10, "entscheidung": 20, "fehler": 30}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
