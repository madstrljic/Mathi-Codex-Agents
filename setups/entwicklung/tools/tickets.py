"""Prüft die lokalen Tickets eines Vorhabens und nennt die formal freien. Liest nur. Benötigt Python ab 3.11.

Format nach issue-tracker-local.md und to-tickets aus mattpocock/skills. Lebenslauf und Abschlussbeleg stehen im
Agentenkatalog unter docs/adr/0004-lokale-tickets-als-standard.md.

Reichweite: Geprüft wird nur die Form der Ticketdateien. Das Werkzeug öffnet weder Git noch eine unter `Quelle`
genannte Datei. `frei` heißt formal frei. Die Standardausgabe trägt nur Ticketzeilen. Die Zeilen `abgleichen` auf
der Fehlerausgabe nennen, was der Agent vor der Übernahme an den Originalen selbst belegt. Bei einem Befund bleibt
die Standardausgabe von `frontier` leer.
"""

import argparse
import hashlib
import json
import posixpath
import re
import stat
import sys
from collections import Counter
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

STATUS = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix", "claimed", "resolved")
WAITING = ("needs-triage", "needs-info", "ready-for-human")
TYPES = ("research", "prototype", "grilling", "task")
AXES = ("Standards", "Spec", "Architektur")
SUPPLEMENT = "Altbindung."
PASSED = ("bestanden", "bestaetigt", "bestätigt")
WAIVED = ("entfaellt", "entfällt")


def field(head, name):
    """Liest `Name: Wert` oder `**Name:** Wert` aus dem Kopf eines Tickets."""
    match = re.search(rf"(?mi)^(?:\*\*)?{re.escape(name)}:(?:\*\*)?[ \t]*(.*?)[ \t]*$", head)
    return match[1] if match else None


def blocks(text):
    """Liefert Belege, Einsprüche, Einwände und Auflagen in Dateifolge mit ihren Zeilen."""
    found = []
    level = 0
    comments = False
    fence = None
    for line in text.splitlines():
        # Ein als Code zitiertes Muster hebt weder einen Einspruch auf noch schließt es ein Ticket.
        if fence:
            if re.fullmatch(rf" {{0,3}}{fence}+[ \t]*", line):
                fence = None
            continue
        if marker := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = marker[1]
        heading = re.match(r" {0,3}(#{1,3})[ \t]+(\w*)", line)
        if heading:
            depth, label = len(heading[1]), heading[2]
            if depth <= 2:
                comments = depth == 2 and label.casefold() == "comments"
            note = depth == 3 and comments and label.casefold() in ("einwand", "auflage")
            if (note or (depth == 2 and label == "Answer") or
                    (depth == 3 and (label == "Einspruch" or (comments and label == "Abschlussbeleg")))):
                level = depth
                found.append((line[heading.start(2):].strip() if note else label, []))
                continue
            if depth <= level:
                level = 0
        if level and line.strip():
            found[-1][1].append(line.strip())
    return found


def same(first, second):
    """Vergleicht zwei Commit-Hashes, von denen einer gekürzt sein darf."""
    return first.startswith(second) or second.startswith(first)


def beleg(lines, criteria):
    """Prüft die Form eines Abschlussbelegs. Liefert Befunde und die Zeilen für den Abgleich mit den Originalen."""
    findings, review, entries = [], [], {}
    for line in lines:
        # Nur feste Schlüssel zählen. Jede andere Zeile im Beleg ist ein Befund und wird nicht gedeutet.
        match = re.fullmatch(r"[-*] (Stand|Kriterium \d+|Votum \w[\w.-]*): (.+)", line)
        if not match:
            findings.append(f"Abschlussbeleg mit unlesbarer Zeile {line!r}")
            continue
        key = re.sub(r"(?<=Kriterium )0+(?=\d)", "", match[1])
        if key in entries:
            findings.append(f"Abschlussbeleg nennt `{key}` doppelt")
        else:
            entries[key] = match[2].strip()

    stand = entries.pop("Stand", "").replace("`", "").lower()
    basis, _, target = stand.partition("..")
    # Ohne Git-Zugriff sind Kurzformen keinem Objektformat zuzuordnen.
    # Bei vollständiger SHA-256-Basis müssen auch Ziel und Voten vollständig sein.
    commit = "[0-9a-f]{64}" if len(basis) == 64 else "[0-9a-f]{7,40}"
    if not re.fullmatch(commit, basis) or not re.fullmatch(commit, target):
        target = None
        findings.append("Abschlussbeleg ohne `Stand: <Basis>..<Ziel>` aus Commit-Hashes")
    elif same(basis, target):
        findings.append("Abschlussbeleg ohne Commit zwischen Basis und Ziel")
    else:
        review.append(("Stand", stand))

    if not criteria:
        findings.append("Abschlussbeleg an einem Ticket ohne Kriterium")
    for key in [f"Kriterium {number}" for number in range(1, criteria + 1)]:
        verdict, _, probe = entries.pop(key, "").partition(" | Probe ")
        if verdict.strip() != "bestanden" or not evidence(probe):
            findings.append(f"Abschlussbeleg ohne `{key}: bestanden | Probe <Aufruf und Ergebnis>`")
        else:
            review.append((key, "bestanden", probe.strip()))

    votes = [(f"Votum {axis}", entries.pop(f"Votum {axis}", "")) for axis in AXES] + sorted(entries.items())
    for key, value in votes:
        verdict, *fields = [part.strip() for part in value.replace("`", "").split(" | ")]
        named = {name: rest.strip() for name, _, rest in (part.partition(" ") for part in fields)}
        if key.startswith("Kriterium"):
            findings.append(f"Abschlussbeleg nennt `{key}`, das Ticket hat {criteria} Kriterien")
        elif not verdict:
            findings.append(f"Abschlussbeleg ohne `{key}`")
        elif verdict not in PASSED + WAIVED:
            findings.append(f"resolved trotz `{key}: {verdict}`")
        elif len(named) != len(fields) or named.keys() - (
                {"Grund", "Quelle"} if verdict in WAIVED else {"Aussteller", "Quelle", "Stand"}):
            findings.append(f"`{key}` mit doppeltem oder unbekanntem Feld")
        elif verdict in WAIVED:
            if not evidence(named.get("Grund")):
                findings.append(f"`{key}: {verdict}` ohne Grund")
            elif "Quelle" in named and not evidence(named["Quelle"]):
                findings.append(f"`{key}: {verdict}` mit unklarer Quelle")
            else:
                review.append((key, verdict, named["Grund"], named.get("Quelle") or "-"))
        elif not all(evidence(named.get(name)) for name in ("Aussteller", "Quelle", "Stand")):
            findings.append(f"`{key}` ohne Aussteller, Quelle oder Stand")
        elif (not re.fullmatch(commit, named["Stand"].lower())
              or (target and not same(named["Stand"].lower(), target))):
            findings.append(f"`{key}` nennt den Stand {named['Stand']}, der Lieferstand ist {target or 'unbekannt'}")
        else:
            # Zwei Langformen können denselben kurzen Lieferstand nennen und einander widersprechen.
            if target and len(named["Stand"]) > len(target):
                target = named["Stand"].lower()
            review.append((key, verdict, named["Aussteller"], named["Quelle"], named["Stand"]))
    return findings, review


def source_key(path):
    """Vergleicht die Schreibweisen lokaler Verweise ohne Dateizugriff."""
    return posixpath.normpath(path.replace("\\", "/")).casefold()


def objections(sections, last, probes, review, prior):
    """Nur Gegenproben und Voten im letzten Beleg nach dem Einwand zählen. Originale bleiben zu sichten."""
    if not probes and all(label in ("Answer", "Einspruch", "Abschlussbeleg") for label, _ in sections):
        return []
    gaps, notes = [], {}
    target = next((row[1].split("..")[1] for row in review if row[0] == "Stand"), "")
    votes = {row[0].removeprefix("Votum "): (row[2].casefold(), source_key(row[3])) for row in review
             if row[0].startswith("Votum ") and not row[0].startswith("Votum " + SUPPLEMENT)
             and row[1] in PASSED and row[4].lower() == target}
    checks = [votes[axis] for axis in AXES if axis in votes]
    if len(set(checks)) != len(checks):
        gaps.append("Schlussachsen mit identischem Aussteller und gleicher Quelle")

    # Erst alle bislang beteiligten Stellen sammeln, auch aus späteren Einträgen vor dem Abschluss.
    previous = set(prior)
    for index, (label, lines) in enumerate(sections):
        if label == "Abschlussbeleg" and index < last:
            for row in beleg(lines, 0)[1]:
                if not row[0].startswith("Votum ") or row[1] not in PASSED:
                    continue
                area = row[0].removeprefix("Votum ")
                previous.add(area.removeprefix(SUPPLEMENT))
                # Nachträge am selben Ziel brauchen neue Stimmen zum ergänzten Prüfumfang.
                if area in votes and same(row[4].lower(), target) and votes[area][1] == source_key(row[3]):
                    del votes[area]
            continue
        if label in ("Answer", "Einspruch", "Abschlussbeleg"):
            continue
        match = re.fullmatch(r"(?:Einwand|Auflage)\s+(\w[\w.-]*)", label)
        if not match or match[1] in notes:
            gaps.append(f"{label} ohne eindeutige ID")
            continue
        key = match[1]
        fields = {m[1]: m[2].strip() for line in lines if
                  (m := re.fullmatch(r"[-*] (Stand|Bisher|Betroffen|Befund|Art): (.+)", line))}
        evidence_only = fields.get("Art") == "Beleglücke"
        old = fields.get("Stand", "").strip("`").lower()
        before, affected = ([v.strip() for v in fields.get(k, "").split(",")] for k in ("Bisher", "Betroffen"))
        if (len(lines) != len(fields) or ("Art" in fields and not evidence_only)
                or not evidence(fields.get("Befund"))
                # Die vor Ziel versionierte Akte kann die eigene künftige Commit-ID nicht enthalten.
                or not ((evidence_only and old == "lieferziel") or re.fullmatch(r"[a-f0-9]{7,40}|[a-f0-9]{64}", old))
                or not strings(before) or not strings(affected)
                or any(not re.fullmatch(r"\w[\w.-]*", v) or v in AXES or v.startswith(SUPPLEMENT)
                       or v.casefold() == "unklar"
                       for v in before + ([] if affected == ["unklar"] else affected))):
            gaps.append(f"{label} offen, Stand, Bisher, Betroffen und Befund prüfen")
            continue
        notes[key] = (label, index, old, affected, evidence_only)
        if index < last:
            previous.update(before)
            if affected != ["unklar"]:
                previous.update(affected)

    for key, (label, index, old, affected, evidence_only) in notes.items():
        areas = previous if affected == ["unklar"] else set(affected)
        reasons = []
        if index > last or not target or (same(target, old) and not (evidence_only and old == target)):
            reasons.append("späterer Abschlussbeleg am korrigierten Stand fehlt")
        else:
            missing = (areas | set(AXES)) - votes.keys()
            if missing:
                reasons.append("Nachprüfung am Ziel fehlt für " + ", ".join(sorted(missing)))
        probe = probes.pop(key, ("", ""))
        detail = probe[1].strip("`").strip()
        if (not evidence(detail) or detail.casefold() in PASSED + WAIVED + ("ok", "ja", "unklar")
                or re.search(r"(?i)\b(nicht\s+bestanden|fehlgeschlagen|gescheitert|failed)\b", detail)
                or probe[0] != target or re.search(r" \| (Stand|Probe) ", detail)):
            reasons.append(f"Gegenprobe {key} am Ziel fehlt")
        else:
            review.append((f"Gegenprobe {key}", "bestanden", *probe))
        if reasons:
            gaps.append(f"{label} offen, " + " · ".join(reasons))
    gaps.extend(f"Gegenprobe {key} ohne Einwand oder Auflage" for key in probes)
    return gaps


def assessment(text, criteria, wayfinding, prior=()):
    """Wertet den letzten Beleg und alle Einwände aus. Der Lookup erhält die offenen Punkte separat.

    Ein Umsetzungsticket belegt mit `### Abschlussbeleg`, ein Wayfinding-Ticket nach dem Original mit `## Answer`.
    Ein späterer `### Einspruch` sperrt, bis ihm ein neuer Beleg folgt. Freitext zählt in keiner Richtung.
    """
    wanted = "Answer" if wayfinding else "Abschlussbeleg"
    sections = blocks(text)
    last = max((i for i, (label, _) in enumerate(sections) if label in (wanted, "Einspruch")), default=-1)
    kind, lines = sections[last] if last >= 0 else (None, [])
    errors, review, gaps = [], [], []
    probes = {}
    if kind == "Einspruch":
        gaps.append("Einspruch gegen den Abschluss ist offen")
    elif kind == "Answer":
        if lines:
            review.append(("Answer", "Antwort im Ticket und Verweis in map.md lesen"))
        else:
            kind = None
    elif kind == "Abschlussbeleg":
        receipt = []
        for line in lines:
            match = re.fullmatch(r"[-*] Gegenprobe (\w[\w.-]*): bestanden \| Stand ([\da-fA-F]+) \| Probe (.+)", line)
            if not match:
                receipt.append(line)
            elif match[1] in probes:
                gaps.append(f"Gegenprobe {match[1]} doppelt")
            else:
                probes[match[1]] = (match[2].lower(), match[3].strip())
        errors, review = beleg(receipt, criteria)
    gaps.extend(objections(sections, last, probes, review, prior))
    return (kind, errors + gaps, review), gaps


def proof(text, criteria, wayfinding):
    return assessment(text, criteria, wayfinding)[0]


def unique(entries):
    obj = {}
    for key, value in entries:
        if key in obj:
            raise ValueError(f"Doppeltes Feld {key}")
        obj[key] = value
    return obj


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def stated(value):
    return isinstance(value, str) and value.strip().casefold() not in ("", "?", "-", "offen", "unbekannt", "tbd", "nein", "fehlt", "abgelehnt", "unknown")


def evidence(value):
    """Ein ausdrücklich negatives Urteil oder ein Vorlagenplatzhalter trägt keine Freigabe."""
    return (stated(value) and value.strip().casefold() not in ("abweichung", "unbelegt")
            and not re.fullmatch(r"<[^<>:/]+>", value.strip()))


def demand(valid, what):
    if not valid:
        raise ValueError(f"Plan prüfen: {what}")


def strings(values):
    return isinstance(values, list) and all(stated(v) for v in values) and len(values) == len(set(values))


def read_plan(path):
    plan = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    demand(isinstance(plan, dict), "Objekt erwartet")
    mode = plan.setdefault("modus", "kurz")
    demand(mode in ("kurz", "autonom", "detailliert"), "Modus")
    demand(mode != "autonom" or evidence(plan.get("delegation")), "Delegation der Aufteilung fehlt")
    demand(all(stated(plan.get(k)) for k in ("basis", "zuschnitt")), "Basis und Zuschnitt")
    req = plan.get("anforderungen")
    demand(isinstance(req, dict) and req, "Anforderungen fehlen")
    for key, r in req.items():
        demand(stated(key) and isinstance(r, dict), f"Anforderung {key}")
        art, old, new = r.get("art"), r.get("vorher"), r.get("nachher")
        demand(art in ("NEW", "REMOVED", "CHANGED", "REFERENCED")
               and (old is None if art == "NEW" else stated(old))
               and (new is None if art == "REMOVED" else stated(new))
               and (old == new) == (art == "REFERENCED"), f"{key} Änderung oder Alt-/Zielzustand")
    items, used, graph = {}, set(), {}
    demand(isinstance(plan.get("tickets"), list) and plan["tickets"], "Tickets fehlen")
    for t in plan["tickets"]:
        demand(isinstance(t, dict), "Ticketobjekt")
        key = t.get("id")
        demand(stated(key) and key.isascii() and key.isdigit() and int(key) > 0
               and key == f"{int(key):02d}" and key not in items, f"Ticketnummer {key}")
        items[key] = t
        for field in ("titel", "ziel", "bereich", "grenze", "adr", "vorgaben", "erfolg", "fehler",
                      "nachweis", "risiken", "rueckweg", "abfolge"):
            demand(stated(t.get(field)), f"{key} {field}")
        for field in ("systeme", "anforderungen", "blocker"):
            demand(strings(t.get(field)) and (t[field] or field == "blocker"), f"{key} {field}")
        demand(set(t["anforderungen"]) <= req.keys(), f"{key} unbekannte Anforderung")
        demand(isinstance(t.get("gilt_weiter", {}), dict), f"{key} gilt_weiter")
        questions = t.get("annahmen", [])
        demand(isinstance(questions, list) and all(
            isinstance(q, dict) and stated(q.get("frage")) and stated(q.get("empfaenger"))
            and isinstance(q.get("blockiert"), bool) for q in questions), f"{key} offene Annahmen")
        used.update(t["anforderungen"])
        graph[key] = t["blocker"]
        flags = t.get("signale")
        demand(isinstance(flags, list) and (flags or stated(t.get("kein_signal"))), f"{key} Signale unbelegt")
        for flag in flags:
            demand(isinstance(flag, dict) and stated(flag.get("objekt")) and flag.get("art") in (
                "NEW SYSTEM", "NEW DATABASE", "NEW CRITICAL LIBRARY", "CRITICAL CHANGE", "PATTERN CHANGE"),
                f"{key} Signal")
            if flag["art"] == "PATTERN CHANGE":
                demand(all(stated(flag.get(k)) for k in ("ebene", "von", "nach")), f"{key} Musterwechsel")
                old, new = (flag[k].strip().casefold() for k in ("von", "nach"))
                demand(old != new, f"{key} Musterwechsel")
                if old == "none":
                    demand(flag["von"] == "None" and stated(flag.get("beleg")),
                           f"{key} bisher kein Muster nur als None mit Beleg")
    demand(used == req.keys(), "nicht zugewiesen " + ", ".join(sorted(req.keys() - used)))
    for key, t in items.items():
        for rid, prior in t.get("gilt_weiter", {}).items():
            demand(rid in t["anforderungen"] and req[rid]["art"] in ("NEW", "CHANGED")
                   and isinstance(prior, str) and prior in items and int(prior) < int(key)
                   and rid in items[prior]["anforderungen"]
                   and rid not in items[prior].get("gilt_weiter", {}),
                   f"{key} gilt_weiter {rid} braucht den ursprünglichen Schnitt")
    order = list(TopologicalSorter(graph).static_order())
    demand(set(order) == items.keys(), "unbekannter Blocker")
    return plan, items, order


def approval(plan, items, order):
    """Prüft Verweise und Reichweite. Ob die Originale tragen, entscheiden die Rollen."""
    stamp = digest({k: v for k, v in plan.items() if k not in ("freigabe", "pruefung")})
    gate = plan.get("freigabe", {})
    demand(isinstance(gate, dict) and isinstance(plan.get("pruefung", {}), dict), "Freigabe oder Prüfung")
    missing = []
    if gate.get("stand") != stamp:
        missing.append("Planstand")
    for name in ("architekt", "solution", "produkt", "nutzer"):
        if name == "nutzer" and plan["modus"] == "autonom":
            continue
        if not evidence(gate.get(name)):
            missing.append(name)
    gaps, scopes = {}, {}
    for key in order:
        t = items[key]
        scope = digest([plan["basis"], t, {i: plan["anforderungen"][i] for i in t["anforderungen"]}])
        scopes[key] = scope
        check = plan.get("pruefung", {}).get(key, {})
        demand(isinstance(check, dict) and isinstance(check.get("zustimmung", {}), dict), f"{key} Prüfung")
        problems = [r for r in ("R1", "R2", "R3", "R4", "R5", "R6") if not evidence(check.get(r))]
        if any(q["blockiert"] for q in t.get("annahmen", [])):
            problems.append("entscheidende Annahme")
        if check.get("stand") != scope:
            problems.append("Ticketstand")
        for system in t["systeme"]:
            vote = check.get("zustimmung", {}).get(system)
            if not isinstance(vote, dict) or vote.get("ja") is not True or not evidence(vote.get("quelle")):
                problems.append("Zustimmung " + system)
        problems.extend("Blocker " + dep for dep in t["blocker"] if gaps[dep])
        gaps[key] = problems
    return stamp, scopes, missing, gaps


def show(plan, items, verdict, detail, selected):
    stamp, scopes, missing, gaps = verdict
    demand(not selected or selected in items, "unbekanntes Ticket")
    writers = Counter(rid for t in items.values() for rid in t["anforderungen"]
                      if rid not in t.get("gilt_weiter", {}))
    print(f"{len(items)} Ticket{'s' if len(items) != 1 else ''} · {plan['modus']} · {plan['zuschnitt']}")
    if detail:
        print("Basis · " + plan["basis"])
    for key, t in items.items():
        if selected and selected != key:
            continue
        blockers = ", ".join(t["blocker"]) or "–"
        print(f"{key} {t['titel']} · {t['bereich']} · {t['ziel']} · {t['adr']} · Blocker {blockers}")
        for rid in t["anforderungen"]:
            r = plan["anforderungen"][rid]
            if prior := t.get("gilt_weiter", {}).get(rid):
                print(f"  REFERENCED {rid} · aus {prior}" + (" · " + r["nachher"] if detail else ""))
                continue
            scope = "Gesamtplan · " if writers[rid] > 1 and r["art"] != "REFERENCED" else ""
            label = f"  {scope}{r['art']} {rid}"
            if r["art"] == "REFERENCED":
                print(label + (" · " + r["vorher"] if detail else ""))
            else:
                print(f"{label}  {r.get('vorher') or '∅'} → {r.get('nachher') or '∅'}")
        if not t["signale"]:
            print("  Keine kritische Änderung" + (" · " + t["kein_signal"] if detail else ""))
        for f in t["signale"]:
            pattern = f" (from {f['von']} to {f['nach']}) · {f['ebene']}" if f["art"] == "PATTERN CHANGE" else ""
            print(f"  {f['art']}{pattern} · {f['objekt']}")
        if detail:
            for q in t.get("annahmen", []):
                scope = "blockiert" if q["blockiert"] else "ohne Sperre"
                print(f"  Annahme ({scope}) · {q['frage']} → {q['empfaenger']}")
            for field in ("grenze", "systeme", "vorgaben", "erfolg", "fehler", "nachweis",
                          "abfolge", "risiken", "rueckweg"):
                value = t[field]
                print(f"  {field} · {', '.join(value) or '–' if isinstance(value, list) else value}")
        if gaps[key]:
            print("  Offen · " + ", ".join(gaps[key]))
        print("  Ticketstand " + scopes[key], file=sys.stderr)
    print("Plan " + stamp, file=sys.stderr)
    if missing:
        print("Freigabe offen · " + ", ".join(missing))
    # Nur die Reichweite anzeigen. Originalauftrag, Start und Voten prüft die Rolle separat.
    gate = plan.get("freigabe", {})
    if "umsetzung" in gate:
        note = gate["umsetzung"]
        ids = note.get("tickets") if isinstance(note, dict) else None
        if (strings(ids) and ids and set(ids) <= items.keys() and gate.get("stand") == stamp == note.get("stand")
                and note.get("status") == "aktiv" and evidence(note.get("auftrag"))
                and evidence(note.get("quelle"))):
            print("Umsetzungsauftrag · " + ", ".join(ids) + " · Original und Startbedingungen prüfen")
        else:
            print("Umsetzungsauftrag · kein aktiver Nachweis für diesen Plan")


def apply_plan(tickets, plan, items, verdict):
    stamp, _, missing, gaps = verdict
    demand(not missing, "Freigabe fehlt " + ", ".join(missing))
    hints = []
    for number, ticket in tickets.items():
        key = f"{number:02d}"
        if key not in items:
            demand(ticket["wayfinding"] and not ticket["plan"], f"{key} fehlt im Plan")
            continue
        t = items[key]
        title = ticket["title"]
        demand(ticket["plan"] == stamp and title in (t["titel"], f"{key}: {t['titel']}") and not ticket["wayfinding"]
               and ticket["blockers"] == sorted(map(int, t["blocker"])), f"{key} weicht vom Plan ab")
        demand(ticket["status"] is not None and ticket["blocked_by"] is not None and ticket["criteria"],
               f"{key} geplantes Ticket ohne Status, Blocked by oder Kriterien")
        ids = field(ticket["head"], "Anforderungen")
        if ids is not None:
            demand(sorted(i.strip() for i in ids.split(",")) == sorted(t["anforderungen"]),
                   f"{key} Anforderungen weichen vom Plan ab")
        # Bei unklarer Wirkung zählen auch die bisherigen Zuständigkeiten aus dem gebundenen Plan.
        ticket["proof"], ticket["einwaende"] = assessment(
            ticket["text"], ticket["criteria"], False, ticket["kontexte"] + t["systeme"])
        if gaps[key]:
            reason = f"{key} gesperrt: " + ", ".join(gaps[key])
            demand(ticket["status"] not in ("claimed", "resolved"), reason)
            hints.append(reason)
            ticket["held"] = True
    missing = items.keys() - {f"{number:02d}" for number in tickets}
    demand(not missing, "Ticket aus dem Plan fehlt: " + ", ".join(sorted(missing)))
    return hints


def linked(path):
    """Erkennt auch Windows-Verzeichnisverknüpfungen und mehrfach verlinkte Dateien."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return (stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1))


def local_blockers(value, titles):
    """Liest die ganze lokale Liste. GitHub-Referenzen und Zahlen im Titel sind keine lokalen Nummern."""
    empty = ("None", "None (can start immediately)", "-")
    if value is None or value in empty:
        return []
    numbers = set()
    for entry in value.split(","):
        ref = entry.strip()
        if re.fullmatch(r"0[1-9]|[1-9][0-9]+", ref):
            number = int(ref)
        elif (ref and ref not in empty and not ref.isdigit() and not re.search(r"#\d|://", ref)
              and len(titles.get(ref, ())) == 1):
            number, = titles[ref]
        else:
            raise ValueError(f"kein eindeutiger lokaler Verweis {ref!r}")
        if number in numbers:
            raise ValueError(f"doppelter Verweis auf {number:02d}")
        numbers.add(number)
    return sorted(numbers)


def ticket_body(text):
    """Interne Notizen sind weder Kriterien noch Inhalt für den Export."""
    return re.split(r"(?mi)^[ \t]*#{2,6}[ \t]+(?:Comments|Answer)\b", text, maxsplit=1)[0]


def headers(head, body, name, findings):
    """Die Altbestandsregel für fehlende Felder darf kein falsch platziertes Feld übergehen."""
    values = {}
    for label in ("Plan", "Status", "Type", "Blocked by", "Anforderungen", "Kontexte", "What to build"):
        value = values[label] = field(head, label)
        count = len(re.findall(rf"(?mi)^[ \t]*(?:[-*+][ \t]+)?(?:\*\*)?{label}(?:\*\*)?[ \t]*:", body))
        if label in ("Kontexte", "Type"):
            # Verwechslungen mit einem Markdown-Abschnitt dürfen die Kopfangabe nicht umgehen.
            heading = rf"(?mi)^[ \t]*#{{2,6}}[ \t]+(?:\*\*)?{label}(?:\*\*)?[ \t]*(?::|#*[ \t]*$)"
            count += len(re.findall(heading, body))
        if label == "Kontexte" and value:
            # Ein unerkannter Listenrest könnte einen betroffenen Bereich unterschlagen.
            following = re.search(r"(?mi)^(?:\*\*)?Kontexte:.*\n(.*)$", head)
            if following and following[1].strip() and not re.match(
                    r"(?i)^(?:\*\*)?(Plan|Status|Type|Blocked by|Anforderungen|What to build):", following[1]):
                findings.append(f"{name}: Kontexte in einer Zeile angeben")
        if label in ("Status", "Blocked by", "What to build"):
            sections = re.findall(rf"(?mi)^[ \t]*##[ \t]+{label}:?[ \t]*#*[ \t]*$", body)
            count += len(sections)
            if label == "What to build" and sections:
                # Auch als Abschnitt ist dies ein Bauauftrag. Der Export prüft den Abschnittsinhalt.
                value = values[label] = sections[0]
        if count > 1:
            findings.append(f"{name}: {label} ist doppelt")
        elif count and not value:
            findings.append(f"{name}: {label} fehlt im Kopf oder ist unlesbar")
    return values


def load(directory):
    issues = directory / "issues"
    if linked(directory) or linked(issues):
        raise ValueError(f"Link im Ticketpfad: {issues.as_posix()}")
    if not issues.is_dir():
        raise ValueError(f"Ordner fehlt: {issues.as_posix()}")
    tickets = {}
    titles = {}
    findings = []
    for path in sorted(issues.iterdir()):
        if linked(path):
            findings.append(f"{path.name}: Link im Ticketordner")
            continue
        if not path.is_file():
            continue
        match = re.fullmatch(r"(0[1-9]|[1-9][0-9]+)-[a-z0-9][a-z0-9-]*\.md", path.name)
        if not match:
            findings.append(f"{path.name}: Dateiname entspricht nicht <NN>-<slug>.md")
            continue
        number = int(match[1])
        if number in tickets:
            findings.append(f"{path.name}: Nummer {match[1]} ist doppelt")
            continue
        text = path.read_text(encoding="utf-8-sig")
        # Statuszeilen stehen laut Original nahe am Anfang. Kommentare und Antworten zählen nicht.
        body = ticket_body(text)
        head = re.split(r"(?m)^[ \t]*##[ \t]+", body, maxsplit=1)[0]
        values = headers(head, body, path.name, findings)
        title = re.search(r"(?m)^# (.+?)[ \t]*$", head)
        if len(re.findall(r"(?m)^[ \t]*#[ \t]+", body)) > 1:
            findings.append(f"{path.name}: Titel ist doppelt")
        status = values["Status"]
        if status is not None and status not in STATUS:
            findings.append(f"{path.name}: unbekannter Status {status!r}")
        if title:
            prefix = re.match(r"(\d+):[ \t]", title[1])
            if prefix and prefix[1] != match[1]:
                findings.append(f"{path.name}: Nummer im Titel weicht ab")
            label = title[1].removeprefix(f"{number:02d}: ")
            titles.setdefault(label, set()).add(number)
            titles.setdefault(f"{number:02d}: {label}", set()).add(number)
        kind = values["Type"]
        if kind is not None and kind not in TYPES:
            findings.append(f"{path.name}: unbekannter Type {kind!r}, das Original kennt " + ", ".join(TYPES))
        boxes = re.findall(r"(?m)^[ \t]*[-*] \[([ xX])\][ \t]+\S", body)
        if len(boxes) != len(re.findall(r"(?m)^[ \t]*(?:[-*+]|\d+[.)])[ \t]+\[[ \txX]?\]", body)):
            findings.append(f"{path.name}: leeres oder unlesbares Kriterium")
        # Wayfinding-Tickets sind laut Original Fragen mit einem der vier Typen. Ein Ticket mit `What to build`
        # oder Kriterien bleibt ein Umsetzungsticket und schuldet den Abschlussbeleg, was immer `Type:` nennt.
        wayfinding = kind in TYPES and not boxes and values["What to build"] is None
        if kind == "grilling" and not wayfinding:
            findings.append(f"{path.name}: Type: grilling und Bauauftrag trennen")
        contexts = []
        if values["Kontexte"] is not None:
            contexts = [item.strip() for item in values["Kontexte"].split(",")]
            if (wayfinding or not strings(contexts) or not all(re.fullmatch(r"[\w-][\w.-]*", c) for c in contexts)
                    or len({c.casefold() for c in contexts}) != len(contexts)):
                findings.append(f"{path.name}: Kontexte als eindeutige IDs am Umsetzungsticket angeben")
        receipt, gaps = assessment(text, len(boxes), wayfinding, contexts)
        tickets[number] = {
            "path": path,
            "text": text,
            "head": head,
            "body": body,
            "plan": values["Plan"],
            "title": title[1] if title else path.stem,
            "status": status,
            "blocked_by": values["Blocked by"],
            "criteria": len(boxes),
            "open": boxes.count(" "),
            "type": kind,
            "kontexte": contexts,
            "wayfinding": wayfinding,
            "proof": receipt,
            "einwaende": gaps,
        }
    for ticket in tickets.values():
        try:
            ticket["blockers"] = local_blockers(ticket["blocked_by"], titles)
        except ValueError as error:
            findings.append(f"{ticket['path'].name}: Blocked by: {error}")
            ticket["blockers"] = []
    return tickets, findings


def unresolved(ticket, tickets):
    return [number for number in ticket["blockers"]
            if number not in tickets or tickets[number]["status"] != "resolved"]


def ancestors(number, tickets):
    """Nennt alle Tickets, auf denen ein Ticket direkt oder über seine Blocker ruht."""
    seen = set()
    queue = list(tickets[number]["blockers"])
    while queue:
        current = queue.pop()
        if current in tickets and current not in seen:
            seen.add(current)
            queue += tickets[current]["blockers"]
    return seen


def state(ticket, tickets, sound):
    status = ticket["status"]
    if status in ("claimed", "resolved", "wontfix"):
        return status
    if ticket.get("held"):
        return "gesperrt"
    if status in WAITING:
        return "wartet"
    if unresolved(ticket, tickets):
        return "blockiert"
    # Ein Befund im Bestand sperrt jede Freigabe des Vorhabens.
    return "frei" if sound else "gesperrt"


def missing_proof(ticket):
    gap = "resolved ohne " + ("Antwort unter `## Answer`" if ticket["wayfinding"] else "Abschlussbeleg")
    if ticket["type"] in TYPES and not ticket["wayfinding"]:
        gap += f" (`Type: {ticket['type']}` befreit ein Ticket mit What to build oder Kriterien nicht)"
    return gap


def github_findings(tickets):
    """Zusätzlich zu load und check. Die lokalen Ausnahmen für Altbestand belegen keinen GitHub-Status."""
    findings = []
    for ticket in tickets.values():
        name = ticket["path"].name
        if ticket["status"] is None and not ticket["wayfinding"]:
            findings.append(f"{name}: Status fehlt")
        if ticket["blocked_by"] is None and not ticket["wayfinding"]:
            findings.append(f"{name}: Blocked by fehlt")
        if ticket["status"] == "resolved" and ticket["proof"][0] is None:
            findings.append(f"{name}: {missing_proof(ticket)}")
    return findings


def check(tickets):
    findings = []
    hints = []
    graph = TopologicalSorter()
    for number, ticket in tickets.items():
        name = ticket["path"].name
        graph.add(number, *[blocker for blocker in ticket["blockers"] if blocker in tickets and blocker != number])
        for blocker in ticket["blockers"]:
            if blocker == number:
                findings.append(f"{name}: blockiert sich selbst")
            elif blocker not in tickets:
                findings.append(f"{name}: unbekannter Blocker {blocker:02d}")
            elif tickets[blocker]["status"] == "wontfix" and ticket["status"] not in ("resolved", "wontfix"):
                findings.append(f"{name}: wartet auf das wontfix-Ticket {blocker:02d}")
        if ticket["status"] != "resolved":
            hints.extend(f"{name}: {gap}" for gap in ticket["einwaende"])
            continue
        if ticket["open"]:
            findings.append(f"{name}: resolved mit {ticket['open']} offenem Kriterium")
        if unresolved(ticket, tickets):
            findings.append(f"{name}: resolved vor seinem Blocker "
                            + ", ".join(f"{blocker:02d}" for blocker in unresolved(ticket, tickets)))
        kind, flaws, _ = ticket["proof"]
        findings += [f"{name}: {flaw}" for flaw in flaws]
        if kind is None:
            # Ohne Beleg trägt der Abschluss keine Freigabe. Das gilt für jedes offene Ticket, das direkt oder über
            # weitere Blocker auf ihm ruht. Ein belegtes Ticket dazwischen heilt den Pfad nicht.
            gap = missing_proof(ticket)
            waiting = sorted(other for other, candidate in tickets.items()
                             if candidate["status"] not in ("resolved", "wontfix")
                             and number in ancestors(other, tickets))
            if waiting:
                findings.append(f"{name}: {gap}, darauf wartet " + ", ".join(f"{other:02d}" for other in waiting))
            else:
                hints.append(f"{name}: {gap}, kein offenes Ticket wartet darauf")
    try:
        graph.prepare()
    except CycleError as error:
        findings.append("Zyklus in Blocked by: " + " -> ".join(f"{number:02d}" for number in error.args[1]))
    return findings, hints


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("befehl", choices=("pruefen", "frontier", "kurz", "details"),
                        help="kurz und details zeigen den Plan, pruefen alle Tickets, frontier formal freie. "
                             "Nur Nachweise im Original tragen den Start.")
    parser.add_argument("--ticket", help="Nur dieses Ticket in der Detailansicht")
    parser.add_argument("vorhaben", type=Path, help="Ordner des Vorhabens, etwa .scratch/<feature>")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        # Ein nicht darstellbares Zeichen aus einem Ticket darf die Ausgabe nicht mitten in der Liste abbrechen.
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    try:
        path = args.vorhaben / "plan.json"
        if args.ticket and args.befehl != "details":
            parser.error("--ticket nur mit details")
        planned = path.exists() or path.is_symlink()
        if args.befehl in ("kurz", "details") or planned:
            demand(not path.is_symlink() and path.is_file(), "plan.json fehlt oder ist keine reguläre Datei")
            plan, items, order = read_plan(path)
            verdict = approval(plan, items, order)
            if args.befehl in ("kurz", "details"):
                show(plan, items, verdict, args.befehl == "details", args.ticket)
                return
        tickets, findings = load(args.vorhaben)
        if planned:
            held = apply_plan(tickets, plan, items, verdict)
        else:
            demand(all(t["plan"] is None for t in tickets.values()), "plan.json zum Ticket fehlt")
            held = []
    except (OSError, ValueError) as error:
        sys.exit(f"Ticketfehler: {error}")
    found, hints = check(tickets)
    findings += found
    free = False
    review = []
    for number in sorted(tickets):
        ticket = tickets[number]
        current = state(ticket, tickets, not findings)
        if args.befehl == "frontier" and current != "frei":
            continue
        free = free or current == "frei"
        blockers = ", ".join(f"{blocker:02d}" for blocker in ticket["blockers"]) or "-"
        print(f"{number:02d}\t{current}\t{ticket['status'] or '-'}\t{blockers}\t"
              f"{ticket['path'].as_posix()}\t{ticket['title']}")
        if args.befehl == "frontier":
            if ticket["wayfinding"] and ticket["type"] == "grilling":
                print(f"klären\t{number:02d}\tgrilling\tOffene Fragen an den Nutzer zurückgeben. "
                      "Frei für das Interview, kein Bau und kein GitHub-Versand.", file=sys.stderr)
            if ticket["plan"]:
                review.append(f"abgleichen\t{number:02d}\tPlan {ticket['plan']} · R1–R6, alle Originalvoten und Mandat")
            review += [f"abgleichen\t{number:02d}\t{blocker:02d}\t" + "\t".join(entry)
                       for blocker in ticket["blockers"] for entry in tickets[blocker]["proof"][2]]
    for hint in hints + held:
        print(f"Hinweis: {hint}", file=sys.stderr)
    if findings:
        sys.exit("Ticketbefunde, keine Freigabe:\n" + "\n".join(f"- {finding}" for finding in findings))
    if review:
        # Die Standardausgabe bleibt bei den Ticketzeilen. Was der Agent am Original belegt, steht daneben.
        print("\n".join(review + ["Formal frei. Vor dem Start jede Zeile `abgleichen` am Original belegen."]),
              file=sys.stderr)
    if args.befehl == "frontier" and not free:
        print("Kein freies Ticket.")


if __name__ == "__main__":
    main()
