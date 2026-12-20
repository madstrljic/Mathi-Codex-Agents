"""Manuelle GitHub-Issues für den Betreiber mit dem lokalen Plan vergleichen. Nur lesend."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from .github_abgleich import context_text, inventory, lieferstand, local, need, regular, sha, tickets
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from github_abgleich import context_text, inventory, lieferstand, local, need, regular, sha, tickets


def read(path):
    regular(path)
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=tickets.unique)


def timestamp(row):
    value = row.get("updated_at")
    need(isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value),
         "UTC-Zeitstempel fehlt")
    return datetime.fromisoformat(value)


def verify(folder, snapshot, repo, stamp):
    """Der Aufrufer liefert den erwarteten Planstand unabhängig vom zu prüfenden Verzeichnis."""
    return compare(folder, snapshot, repo, stamp, local(folder))[0]


def compare(folder, snapshot, repo, stamp, work):
    items = {f"{n:02d}": t for n, t in work.items()}
    _, marked = inventory(snapshot, repo, folder.name, items.keys())
    need(not marked and all(snapshot.get(k) == {} for k in ("bindungen", "vormerkungen", "abnahmen")),
         "Marker oder fehlender bzw. nicht leerer Betreiberstand")
    regular(folder / "plan.json")
    plan, planned, _ = tickets.read_plan(folder / "plan.json")
    need(sha(stamp) and plan["freigabe"]["stand"] == stamp and planned.keys() == items.keys(),
         "Erwarteter Planstand oder Ticketmenge weicht ab")
    originals = read(folder / "originale.json")
    need(isinstance(originals, list) and len(originals) == len(items), "Originalbestand unvollständig")
    issues = {i["number"]: i for i in snapshot["issues"] if "pull_request" not in i}
    results, used = {}, set()
    for row in originals:
        need(isinstance(row, dict), "Originaleintrag fehlt")
        key, number, uid = row.get("position"), row.get("nummer"), row.get("github_id")
        need(key in items and key not in results and type(number) is int and number in issues
             and number not in used and type(uid) is int and uid == issues[number]["id"],
             f"{key} Position, Nummer oder GitHub-ID fehlt, weicht ab oder ist doppelt")
        used.add(number)
        ticket, issue = items[key], issues[number]
        need(ticket["plan"] == stamp and ticket["status"] in ("ready-for-agent", "claimed", "resolved"),
             f"{key} Ticket oder Planprüfung ungeklärt")
        url = f"https://github.com/{repo}/issues/{number}"
        refs = re.findall(r"https://github\.com/[\w.-]+/[\w.-]+/issues/[^\s)>]+", plan["pruefung"][key]["R1"])
        need(row.get("url") == url and set(refs) == {url} and issue["title"] == planned[key]["titel"]
             and row.get("titel", issue["title"]) == issue["title"],
             f"{key} URL, Planverweis R1 oder Titel weicht ab")
        need(issue["state"] == "open" and issue["state_reason"] is None and not issue["assignees"],
             f"{key} Zustand oder Zuweisung beim Betreiber klären")
        body = issue["body"]
        need(body and body.strip() and not re.search(r"<!--\s*katalog\s*:", body, re.I)
             and sha256(body.encode()).hexdigest() == row.get("inhalt_sha256"),
             f"{key} Marker oder abweichender Beschreibungstext")
        ids, extra = row.get("kriterien"), row.get("zusaetzlich", [])
        scope = set(ticket["anforderungen"])
        need(ids and tickets.strings(ids) and tickets.strings(extra) and set(extra) <= set(ids) <= scope,
             f"{key} Original-IDs fehlen oder widersprechen dem bestätigten Plan")
        need(timestamp(issue) >= timestamp(row), f"{key} Abruf älter als Original")
        gaps = []
        if ticket.get("held"):
            gaps.append("Teilfreigabe des Plans oder Vorleistung prüfen")
        if ticket["einwaende"]:
            gaps.append("Offene Einwände oder Auflagen im lokalen Ticket prüfen")
        if issue["updated_at"] != row["updated_at"] or issue["comments"]:
            gaps.append("Betreiber muss Änderungen und Kommentare am Original prüfen")
        results[key] = dict(nummer=number, github_id=uid, inhalt_sha256=row["inhalt_sha256"],
                            updated_at=issue["updated_at"], kommentare=issue["comments"],
                            anforderungen=sorted(scope), nur_im_plan=sorted(scope - set(ids)), sperren=gaps)
    report = dict(repository=repo, vorhaben=folder.name, plan=stamp, abruf=tickets.digest(snapshot),
                  empfaenger="Betreiber", freigabe=False, positionen=results)
    return report, plan, originals


def external(path, root):
    need(path and not path.resolve().is_relative_to(root.resolve()), "Externer Betreiberbeleg fehlt")
    return read(path.absolute())


def sighting(args, folder, work, snapshot, path, local_hash, previous):
    report, plan, originals = compare(folder, snapshot, args.repo, args.plan, work)
    key = args.ticket
    row = report["positionen"][key]
    receipt = external(path, folder.parents[1])
    seen = timestamp({"updated_at": receipt["gesichtet_am"]})
    comments = snapshot["kommentare"]
    need(isinstance(comments, dict) and comments.keys() == {key, *previous}, "Kommentarzuordnung fehlt")
    expected = dict(repository=args.repo, vorhaben=folder.name, plan=args.plan, position=key,
                    nummer=row["nummer"], github_id=row["github_id"], inhalt_sha256=row["inhalt_sha256"],
                    abruf=report["abruf"], lokal=local_hash, stand=args.stand, instanz=args.instanz,
                    kontext=tickets.digest([plan, originals, previous]), vorleistungen=previous,
                    betreiber=args.betreiber, gesichtet_am=receipt["gesichtet_am"], befund="bestätigt",
                    kommentare=tickets.digest(comments))
    need(tickets.digest(receipt) == tickets.digest(expected) and seen <= datetime.now(timezone.utc),
         "Sichtungsquittung fehlt oder weicht ab")
    issues = {i["number"]: i for i in snapshot["issues"]}
    ids = set()
    for pos, entries in comments.items():
        issue = issues[report["positionen"][pos]["nummer"]]
        context_text(pos, work[int(pos)], snapshot.get("kontexte", {}).get(pos, {}))
        labels = snapshot.get("pflichtlabels", {}).get(pos, [])
        present = [v.get("name") if isinstance(v, dict) else v for v in issue["labels"]]
        need(tickets.strings(labels) and all(v in present for v in labels), "Pflichtlabel fehlt")
        need(isinstance(entries, list) and len(entries) == issue["comments"] and timestamp(issue) <= seen,
             "Abruf oder Sichtung unvollständig")
        for item in entries:
            uid = item["id"]
            url = f"https://github.com/{args.repo}/issues/{issue['number']}#issuecomment-{uid}"
            need(type(uid) is int and uid > 0 and uid not in ids and item["html_url"] == url
                 and timestamp(item) <= timestamp(issue) and tickets.stated(item["user"]["login"])
                 and isinstance(item["body"], str) and item["body"].strip(), "Kommentar prüfen")
            ids.add(uid)
    return issues[row["nummer"]], seen


def manual(args):
    """Nur die vorgelegte Sichtung prüfen. Authentizität und Vollständigkeit verantwortet der Betreiber."""
    folder = args.vorhaben.absolute()
    root, key = folder.parents[1], args.ticket
    snapshot = external(args.snapshot, root)
    head = lieferstand._git(root, "rev-parse", "--show-prefix", "--verify", "HEAD")
    need(sha(args.stand, 40) and head.splitlines() == ["", args.stand], "Stand oder Projektwurzel weicht ab")
    need(all(tickets.evidence(v) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", v)
             for v in [args.instanz, args.betreiber]), "Instanz und Betreiber fehlen")
    work = local(folder)
    ticket = work[int(key)]
    previous = {}
    for n in tickets.ancestors(int(key), work):
        dep = work[n]
        need(dep["status"] == "resolved" and not dep["einwaende"], "Vorleistung offen")
        target = {line[0]: line[1] for line in dep["proof"][2]}["Stand"].split("..")[1]
        need(sha(target, 40), "Lieferziel unvollständig")
        lieferstand._git(root, "merge-base", "--is-ancestor", target, args.stand)
        previous[f"{n:02d}"] = dict(lokal=dep["lokal"], originale="bestätigt")
    state = tickets.state(ticket, work, True)
    # Nur die von tickets.py als vollständig erkannten, noch nachzuprüfenden Befunde zulassen.
    pending = []
    for gap in ticket["einwaende"]:
        note = re.fullmatch(r"((?:Einwand|Auflage) (\w[\w.-]*)) offen, späterer Abschlussbeleg "
                            r"am korrigierten Stand fehlt · Gegenprobe \2 am Ziel fehlt", gap)
        need(note, "Unklarer Einwand oder Einspruch")
        pending.append(note[1])
    need(state in ("frei", "claimed") and not ticket["proof"][0], "Ticket gesperrt")
    issue, seen = sighting(args, folder, work, snapshot, args.sichtung, ticket["lokal"], previous)
    comments = snapshot["kommentare"][key]
    text = ticket["text"]
    if state == "claimed":
        # Nur die Übernahmezeile und den Status rückwärts abgleichen. Keine Akte schreiben.
        text, _, start = text.removesuffix("\n").rpartition("\n")
        date = re.fullmatch(r"Startabgleich (\d{4}-\d\d-\d\d): Basis " + args.stand
                            + r"\. Instanz " + re.escape(args.instanz) + r"\. \S.*", start)
        need(date and start.count("Instanz ") == 1 and "\n## Comments\n" in ticket["text"] and
             (not pending or text.endswith("\n### Übernahme")) and
             all(f"Blocker {n:02d}: " in start for n in ticket["blockers"]), "Startabgleich fehlt")
        text = text.removesuffix("\n### Übernahme").removesuffix("\n## Comments")
        text, count = re.subn(r"(?mi)^((?:\*\*)?Status:(?:\*\*)?[ \t]*)claimed(?=[ \t]*$)",
                              r"\g<1>ready-for-agent", text)
        need(count == 1 and comments, "Übernahme fehlt")
        prior = external(args.vorher_abruf, root)
        old, before = sighting(args, folder, work, prior, args.vorher_sichtung, tickets.digest(text), previous)
        comments, reply = comments[:-1], comments[-1]
        body = ("Lokale Umsetzung übernommen. Die fachliche Prüfung und die Abnahme stehen noch aus.\n\n"
                f"Status: claimed\nInstanz: {args.instanz}\nBasis: {args.stand}")
        restored = dict(snapshot, issues=[old if i is issue else i for i in snapshot["issues"]],
                        kommentare={**snapshot["kommentare"], key: comments})
        changed = dict(old, updated_at=issue["updated_at"], comments=old["comments"] + 1)
        need(tickets.digest(restored) == tickets.digest(prior) and tickets.digest(issue) == tickets.digest(changed)
             and reply["user"]["login"] == args.betreiber and reply["body"] == body
             and before <= timestamp(reply) <= seen and date[1] == reply["updated_at"][:10],
             "Rückmeldung oder Vorzustand weicht ab")
    else:
        need(not args.vorher_sichtung and not args.vorher_abruf, "Unerwarteter Vorzustand")
    need(not re.search(r"(?im)^\s*Startabgleich\b", text)
         and not any(re.search(r"(?i)\bclaimed\b", c["body"]) for c in comments), "Bereits übernommen")
    return dict(position=key, nummer=issue["number"], freigabe=False, empfaenger="Betreiber", abnahmesperren=pending,
                aktion="in_arbeit" if state == "claimed" else "uebergabe_pruefen")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("vorhaben", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--repo", required=True, help="Erwartetes Repository, owner/repo")
    parser.add_argument("--plan", required=True, help="Bestätigter Planstand aus der Übergabe")
    parser.add_argument("--ticket", help="Nur diese manuelle Zuordnung mit externer Sichtung prüfen")
    parser.add_argument("--stand")
    parser.add_argument("--instanz")
    parser.add_argument("--betreiber")
    parser.add_argument("--sichtung", type=Path)
    parser.add_argument("--vorher-sichtung", type=Path)
    parser.add_argument("--vorher-abruf", type=Path)
    args = parser.parse_args()
    if any(v is not None for v in (args.ticket, args.stand, args.instanz, args.betreiber,
                                   args.sichtung, args.vorher_sichtung, args.vorher_abruf)):
        try:
            print(json.dumps(manual(args)))
            return 0
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, RecursionError,
                subprocess.SubprocessError):
            print("Manuelle Zuordnung gesperrt. Betreiber muss Stand und Belege prüfen.", file=sys.stderr)
            return 2
    try:
        report = verify(args.vorhaben.absolute(), read(args.snapshot.absolute()), args.repo, args.plan)
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        return int(any(r["sperren"] for r in report["positionen"].values()))
    except (ValueError, KeyError, TypeError, OSError, RecursionError) as error:
        print(f"Kein Bestandsabgleich: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
