"""Lokale GitHub-Issue-Entwürfe und Abgleich mit einem expliziten Datenstand. Keine Netzwerkzugriffe."""
import argparse
from graphlib import TopologicalSorter
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import tickets, lieferstand
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tickets
    import lieferstand


def need(ok, message):
    if not ok:
        raise ValueError(message)


def regular(path, directory=False):
    for p in (path, *path.parents):
        if p.is_symlink() or getattr(p.lstat(), "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Verweis im Pfad {p}")
    need(path.is_dir() if directory else path.is_file() and path.stat().st_nlink == 1,
         f"Kein regulärer Pfad {path}")


def issue_text(key, head, body):
    """Übernimm nur freigegebene Felder samt eingerückter Fortsetzung."""
    need(re.search(r"(?m)^# \S", head), f"{key} eindeutiger Titel fehlt")
    task = r"^[ \t]*[-*] \[[ xX]\]"
    more = r"([^\n]+(?:\n(?![ \t]*[-*] \[)[ \t]+[^\n]+)*)"
    field = re.search(r"(?mi)^(?:\*\*)?What to build:(?:\*\*)?[ \t]*" + more, head)
    section = re.search(r"(?ims)^[ \t]*##[ \t]+What to build:?[ \t]*#*[ \t]*\n"
                        r"(.*?)(?=^[ \t]*##[ \t]|\Z)", body)
    description = (field or section)[1].strip() if field or section else ""
    checks = re.findall(task + r"[ \t]+" + more, body, re.MULTILINE)
    need(description and not re.search(task, description, re.MULTILINE) and checks,
         f"{key} Zweck und Kriterien getrennt angeben")
    return description, checks


def local(folder):
    regular(folder, True)
    regular(folder / "issues", True)
    need(folder.parent.name == ".scratch" and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", folder.name),
         "Vorhaben unter .scratch/<slug> angeben")
    for path in (folder / "issues").iterdir():
        regular(path)
    items, findings = tickets.load(folder)
    planfile = folder / "plan.json"
    planned = {}
    if planfile.exists() or planfile.is_symlink():
        regular(planfile)
        plan, planned, order = tickets.read_plan(planfile)
        tickets.apply_plan(items, plan, planned, tickets.approval(plan, planned, order))
    else:
        need(all(t["plan"] is None for t in items.values()), "Plan fehlt")
    findings += tickets.check(items)[0] + tickets.github_findings(items)
    need(items and not findings, " | ".join(findings) or "Keine Tickets")
    for num, t in items.items():
        key = f"{num:02d}"
        need(num > 0 and t["path"].name.startswith(key + "-"), "Nicht kanonische Ticketnummer")
        text, body, head = t["text"], t["body"], t["head"]
        ids = tickets.field(head, "Anforderungen")
        expected = planned.get(key, {}).get("anforderungen")
        refs = [v.strip() for v in ids.split(",")] if ids is not None else expected
        if not t["wayfinding"]:
            need(refs and tickets.strings(refs) and (not expected or set(refs) == set(expected))
                 and all(re.fullmatch(r"[\w.-]+", rid) for rid in refs), f"{key} Anforderungs-IDs prüfen")
        t["anforderungen"] = refs or []
        t["lokal"] = tickets.digest(text)
        if t["wayfinding"]:
            continue
        t["zweck"], t["kriterien"] = issue_text(key, head, body)
    return items


def sha(value, length=64):
    return isinstance(value, str) and re.fullmatch(f"[a-f0-9]{{{length}}}", value)


def inventory(snapshot, repo, slug, keys):
    need(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo) and repo.split("/")[1] not in (".", ".."),
         "Repository als owner/repo angeben")
    need(isinstance(snapshot, dict) and snapshot.get("repository") == repo and
         snapshot.get("vollstaendig") is True and isinstance(snapshot.get("issues"), list),
         "Repository oder vollständiger Abruf aller offenen und geschlossenen Issues fehlt")
    marker = f"<!-- katalog:{repo}/{slug}/"
    rows, found, identities = {}, {}, set()
    for issue in snapshot["issues"]:
        need(isinstance(issue, dict) and issue.get("repository_url") ==
             "https://api.github.com/repos/" + repo, "Fremdes Repository")
        number = issue.get("number")
        uid = issue.get("id")
        need(all(type(i) is int and i > 0 for i in [number, uid]) and number not in rows
             and uid not in identities, "Doppelte oder ungültige GitHub-ID")
        identities.add(uid)
        rows[number] = issue
        if "pull_request" in issue:
            pr = issue["pull_request"]
            need(isinstance(pr, dict) and pr.get("url") == f"{issue['repository_url']}/pulls/{number}",
                 "Unklare Pull-Request-Kennzeichnung")
            continue
        need("body" in issue and (issue["body"] is None or isinstance(issue["body"], str))
             and isinstance(issue.get("title"), str) and issue["title"].strip()
             and issue.get("state") in ("open", "closed")
             and isinstance(issue.get("updated_at"), str) and issue["updated_at"].strip()
             and type(issue.get("comments")) is int and issue["comments"] >= 0
             and all(isinstance(issue.get(k), list) for k in ("labels", "assignees")),
             "Unvollständiger Issue-Stand")
        raw = issue["body"] or ""
        if marker not in raw:
            continue
        hits = re.findall(re.escape(marker) + r"(\d+) -->", raw)
        need(len(hits) == 1 and raw.count("<!-- katalog:") == 1 and hits[0] in keys and
             hits[0] not in found, "Unbekannte oder doppelte Ticketbindung")
        found[hits[0]] = issue
    for field in ("bindungen", "vormerkungen", "abnahmen", "zusatz", "pflichtlabels", "kontexte"):
        part = snapshot.get(field, {})
        need(isinstance(part, dict) and part.keys() <= keys, f"Verwaiste oder ungültige {field}")
    owners = {(field, issue[field]): key for key, issue in found.items() for field in ("id", "number")}
    links = snapshot.get("bindungen", {})
    for key, link in links.items():
        issue = found.get(key)
        need(isinstance(link, dict) and issue and
             all(type(link.get(k)) is int and issue[k] == link[k] for k in ("id", "number")) and
             all(sha(link.get(k)) for k in ("stand", "inhalt")) and
             ("lokal" not in link or sha(link["lokal"])), f"{key} Bindung oder Issue-Identität prüfen")
        if link.keys() & {"abschluss", "abnahme", "commit"}:
            need(link.get("abschluss") is True and sha(link.get("abnahme")) and sha(link.get("commit"), 40)
                 and "lokal" in link, f"{key} ungültige Abschlussquittung")
    for key, pending in snapshot.get("vormerkungen", {}).items():
        need(isinstance(pending, dict) and sha(pending.get("entwurf")), f"{key} ungültige Vormerkung")
        if key in links:
            need(pending.keys() == {"entwurf", "id", "number", "aktion", "basis"} and
                 pending["aktion"] in ("aktualisieren", "schliessen") and sha(pending["basis"]) and
                 all(pending[k] == links[key][k] for k in ("id", "number")) and not links[key].get("abschluss"),
                 f"{key} Vormerkung passt nicht zur Bindung")
        else:
            need(pending.keys() in ({"entwurf"}, {"entwurf", "id", "number"}),
                 f"{key} ungültige Vormerkung für Anlage")
        if "id" in pending:
            for field in ("id", "number"):
                value = pending[field]
                need(type(value) is int and value > 0 and owners.setdefault((field, value), key) == key,
                     f"{key} ungültige oder anderweitig belegte {field} der Vormerkung")
    return marker, found


def context_text(key, ticket, entries):
    """Nur ausdrücklich freigegebene Prüftexte exportieren, nie interne Akten kopieren."""
    names = ticket.get("kontexte", [])
    need(isinstance(entries, dict) and set(entries) == set(names),
         f"{key} Kontexte und Prüfaufträge stimmen nicht überein")
    if not names:
        return ""
    rows = ["## Prüfauftrag je Kontext"]
    for name in names:
        item = entries[name]
        need(isinstance(item, dict) and set(item) == {"ids", "pruefung"},
             f"{key} {name} erwartet ids und pruefung")
        ids, check = item["ids"], item["pruefung"]
        need(tickets.strings(ids) and ids and set(ids) <= set(ticket["anforderungen"])
             and tickets.stated(check) and check.isprintable(),
             f"{key} {name} braucht eigene Anforderungsbezüge und eine einzeilige Prüfung")
        rows.append(f"- {name} ({', '.join(ids)}) – {check.strip()}")
    return "\n\n" + "\n".join(rows)


def payload(key, ticket, marker, blocks, extra, *, contexts=None):
    need(isinstance(extra, str), f"{key} unlesbarer Zusatz")
    body = f"## Ziel\n{ticket['zweck']}\n\n## Akzeptanzkriterien\n"
    done = ticket["status"] == "resolved"
    body += "\n".join(("- [x] " if done else "- [ ] ") + line for line in ticket["kriterien"])
    body += "\n\n## Anforderungen\n" + ", ".join(ticket["anforderungen"])
    body += context_text(key, ticket, {} if contexts is None else contexts)
    body += "\n\n## Abhängigkeiten\n" + (", ".join(blocks) or "Keine")
    body += "\n\nBearbeitung im Projekt · " + ticket["status"]
    if extra:
        body += "\n\n" + extra.strip()
    content = ticket["title"] + "\n" + body
    need("<!-- katalog:" not in content and len(content) < 64000 and
         not re.search(r"(?i)\b(?:clos(?:e[sd]?)|fix(?:e[sd])?|resolv(?:e[sd]?))\s*:?\s*(?:(?:\S+/[^\s#]+)?#|https?://[^/\s]+/[^/\s]+/[^/\s]+/issues/)\d+", content),
         f"{key} Marker, Länge oder Schließverweis prüfen")
    return {"title": ticket["title"], "body": body + f"\n\n{marker}{key} -->"}


def reconcile(folder, snapshot, repo):
    """Erzeugt einen Plan. Nur der Aufrufer kann nach einer bestätigten Beobachtung Quittungen sichern."""
    items = local(folder)
    marker, found = inventory(snapshot, repo, folder.name, {f"{n:02d}" for n in items})
    results, bound, done = {}, set(), set()
    for num in TopologicalSorter({n: t["blockers"] for n, t in items.items()}).static_order():
        key, ticket = f"{num:02d}", items[num]
        issue = found.get(key)
        link = snapshot.get("bindungen", {}).get(key)
        pending = snapshot.get("vormerkungen", {}).get(key)
        blockers = [f"{n:02d}" for n in ticket["blockers"]]
        action = results[key] = {"lokal": tickets.state(ticket, items, True),
                                 "anforderungen": ticket["anforderungen"], "blocker": blockers}
        contexts = snapshot.get("kontexte", {}).get(key, {})
        need(isinstance(contexts, dict) and set(contexts) == set(ticket["kontexte"]),
             f"{key} Kontexte und Prüfaufträge stimmen nicht überein")
        if pending and not issue:
            action.update(aktion="pruefen", luecken=["Vorgemerkte Anlage beim Betreiber nachweisen, nicht erneut senden"])
            continue
        if ticket.get("held"):
            action.update(aktion="pruefen", luecken=["Ticketstand oder Teilfreigabe fehlt"])
            continue
        if ticket["wayfinding"] or ticket["status"] == "wontfix":
            action.update(aktion="klaeren", grund="Entscheidung oder Verwerfung einzeln abgleichen")
            if ticket["wayfinding"] and ticket["type"] == "grilling":
                action.update(typ="grilling", grund="Nutzerentscheid am Original prüfen. Offene Fragen "
                              "zurückgeben. Klärung ist kein Umsetzungsticket und kein Versand.")
            continue
        if not set(blockers) <= bound:
            action.update(aktion="warten", grund="Bestätigte Issue-Nummern der Vorleistungen fehlen")
            continue
        if ticket["status"] == "claimed" and not set(blockers) <= done:
            action.update(aktion="pruefen", luecken=["Übernahme ohne bestätigte Vorleistung"])
            continue
        refs = ["#" + str(found[b]["number"]) for b in blockers]
        extra = snapshot.get("zusatz", {}).get(key, "")
        labels = snapshot.get("pflichtlabels", {}).get(key, [])
        need(tickets.strings(labels) and all(name == name.strip() for name in labels),
             f"{key} Pflichtlabels prüfen")
        doc = payload(key, ticket, marker, refs, extra, contexts=contexts)
        draft = {**doc, "labels": labels} if labels else doc
        if not issue:
            need(ticket["status"] not in ("claimed", "resolved"), f"{key} laufendes Ticket ohne Issue")
            need(not any(i.get("title") == doc["title"] and "pull_request" not in i for i in snapshot["issues"]),
                 f"{key} gleichnamiges Issue ohne passende Bindung")
            action.update(aktion="anlegen", payload=draft, vormerkung={"entwurf": tickets.digest(draft)})
            continue
        if pending and not link and (pending["entwurf"] != tickets.digest(draft) or
                                     "id" in pending and any(pending[k] != issue[k] for k in ("id", "number"))):
            action.update(aktion="konflikt", grund="Entwurf oder Issue-Identität weicht von der Vormerkung ab")
            continue
        present = [v.get("name") if isinstance(v, dict) else v for v in issue["labels"]]
        if not all(name in present for name in labels):
            action.update(aktion="konflikt", grund="Projektlabel fehlt")
            continue
        contract = payload(key, {**ticket, "status": "ready-for-agent"}, marker, refs, extra, contexts=contexts)
        receipt = {"number": issue["number"], "id": issue["id"], "stand": tickets.digest(issue),
                   "inhalt": tickets.digest([contract, ticket["plan"], sorted(labels)]),
                   "lokal": ticket["lokal"]}
        action["nummer"] = issue["number"]
        identical = issue["title"] == doc["title"] and issue["body"].replace("\r\n", "\n") == doc["body"]
        closed = issue["state"] == "closed"
        if closed and ticket["status"] != "resolved":
            action.update(aktion="konflikt", grund="Extern geschlossen, lokal offen")
            continue
        if not link:
            if identical and not closed and ticket["status"] not in ("claimed", "resolved"):
                action.update(aktion="zuordnen", quittung=receipt)
            else:
                action.update(aktion="konflikt", grund="Bestehendes Issue ohne bestätigte Erstzuordnung")
            continue
        gate = snapshot.get("abnahmen", {}).get(key, {})
        closing = ticket["status"] == "resolved"
        change = "schliessen" if closing else "aktualisieren"
        patch = {**doc, "state": "closed", "state_reason": "completed"} if closing else doc
        reservation = {"aktion": change, "entwurf": tickets.digest(patch), "id": link["id"],
                       "number": link["number"],
                       "basis": tickets.digest([link, ticket["lokal"], sorted(labels), gate if closing else None])}
        if pending:
            if pending != reservation:
                action.update(aktion="konflikt", grund="Vorgemerkter Auftrag oder Abnahme verändert")
                continue
            if link["stand"] == receipt["stand"]:
                action.update(aktion="pruefen", luecken=["Vorgemerkte Änderung noch nicht belegt, nicht erneut senden"])
                continue
            if not identical or closed != closing:
                action.update(aktion="konflikt", grund="Original weicht von vorgemerkter Änderung ab")
                continue
        final = {**receipt, "abschluss": True, "abnahme": tickets.digest(gate)}
        if ticket["status"] == "resolved" and link.get("inhalt") != receipt["inhalt"]:
            action.update(aktion="konflikt", grund="Umfang seit der letzten Bestätigung geändert")
            continue
        if closed:
            if not identical or issue.get("state_reason") != "completed" or not set(blockers) <= done:
                action.update(aktion="konflikt", grund="Abschluss oder Vorleistung weicht ab")
                continue
            if gate and link.get("commit") and link == {**final, "commit": link["commit"]}:
                _, gaps = lieferstand.historisch(folder, ticket, gate, link["commit"])
                if gaps:
                    action.update(aktion="pruefen", luecken=gaps)
                    continue
                action["aktion"] = "abgeschlossen"
                bound.add(key)
                done.add(key)
                continue
            if link.get("abschluss"):
                action.update(aktion="konflikt", grund="Bestätigter Abschluss oder Abnahme verändert")
                continue
        if ticket["status"] == "resolved":
            if not set(blockers) <= done:
                action.update(aktion="warten", grund="Quittung der Vorleistung fehlt")
                continue
            commit, gaps = lieferstand.historisch(folder, ticket, gate)
            if gaps:
                action.update(aktion="pruefen", luecken=gaps)
            elif closed:
                action.update(aktion="abschluss_pruefen", quittung={**final, "commit": commit})
            elif link["stand"] != receipt["stand"] or link.get("abschluss"):
                action.update(aktion="konflikt", grund="Original vor Abschluss erneut abgleichen")
            else:
                action.update(aktion=change, payload=patch, vormerkung=reservation)
            continue
        if link.get("abschluss"):
            action.update(aktion="konflikt", grund="Wiedereröffnung oder neuer Auftrag")
        elif identical and link == receipt:
            bound.add(key)
            if not set(blockers) <= done:
                action["aktion"] = "warten"
            elif action["lokal"] == "frei":
                action["aktion"] = "uebergabe_pruefen"
            else:
                action["aktion"] = "in_arbeit" if action["lokal"] == "claimed" else "warten"
        elif identical:
            action.update(aktion="rueckmeldung_pruefen", quittung=receipt)
        elif link["stand"] != receipt["stand"]:
            action.update(aktion="konflikt", grund="Issue oder Rückmeldung geändert, Original und Soll klären")
        else:
            action.update(aktion=change, payload=patch, vormerkung=reservation)
    return dict(repository=repo, vorhaben=folder.name, nur_lokal=True,
                abgeschlossen=len(done) == len(items), tickets=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vorhaben", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--repo", required=True, help="Erwartetes Repository, owner/repo")
    args = parser.parse_args()
    try:
        regular(args.snapshot)
        obj = json.loads(args.snapshot.read_text(encoding="utf-8-sig"), object_pairs_hook=tickets.unique)
        result = reconcile(args.vorhaben.absolute(), obj, args.repo)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return int(any(t["aktion"] in ("konflikt", "pruefen", "klaeren") for t in result["tickets"].values()))
    except (ValueError, KeyError, TypeError, OSError, RecursionError) as error:
        print(f"Kein Abgleich: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
