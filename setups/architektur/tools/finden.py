"""Lokale Anforderungssuche an einem festen Commit. Kein Projektcode, kein Netz."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
try:
    import sqlite3
except ImportError:
    sqlite3 = None

INDEX = "architektur/wirkung.json"
STOP = set("""aber alle als alt am an auch auf aus bei bitte da das dass de dein dem den der des
die durch ein eine einem einen einer es etwas fuer gilt hat im in ist kann man mit macht
mehr muss muessen nach neue neuen neuer noch nun oder ohne soll sollen sind so statt ueber um
und uns von vor war was welche welcher wenn wer wie wir wo zu zum zur the for and are how can
our from should that this with""".split())


def git(*args, data=None):
    env = dict(os.environ, GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
    return subprocess.run(["git", "--no-replace-objects", *args], env=env, input=data,
                          capture_output=True, check=True).stdout


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Doppelter JSON-Schlüssel")
        result[key] = value
    return result


def read(sha):
    """Lies reguläre Git-Blobs anhand ihrer Objekt-IDs, auch bei Sonderzeichen im Pfad."""
    size, prefix = git("rev-parse", "--show-object-format", "--show-prefix").splitlines()
    if prefix or len(sha) != {b"sha1": 40, b"sha256": 64}.get(size) or not re.fullmatch("[0-9a-f]+", sha):
        raise ValueError("Git-Wurzel und volle Commit-ID erforderlich")
    if git("cat-file", "-t", sha).strip() != b"commit":
        raise ValueError("Kein Commit")
    files = {}
    for raw in git("ls-tree", "-rlz", sha).split(b"\0"):
        if raw.startswith(b"100"):
            info, path = raw.split(b"\t", 1)
            _, _, oid, length = info.split()
            files[path.decode("utf-8")] = (oid, int(length))

    def blobs(names):
        if not names <= files.keys():
            raise ValueError("Reguläre Git-Datei fehlt: " + min(names - files.keys()))
        if sum(files[x][1] for x in names) > 32 * 1024**2:
            raise ValueError("Belege über 32 MiB, nach Bereichen getrennt prüfen")
        batch = git("cat-file", "--batch", data=b"".join(files[x][0] + b"\n" for x in names))
        pos = 0
        for path in names:
            start = batch.index(b"\n", pos) + 1
            oid, n = files[path]
            if batch[pos:start].split() != [oid, b"blob", str(n).encode()]:
                raise ValueError("Git-Objekt fehlt")
            yield path, batch[start:start+n].decode("utf-8-sig")
            pos = start + n + 1

    data = json.loads(dict(blobs({INDEX}))[INDEX], object_pairs_hook=unique)
    if data["version"] != 1:
        raise ValueError("Wirkungsindex v1 erforderlich")
    docs = dict(blobs({item["ref"] for item in data["requirements"].values()} & files.keys()))
    return Catalog(sha, data, docs, files)


def normalize(text):
    text = re.sub(r"(?<=[a-zäöü])(?=[A-ZÄÖÜ])", " ", text)
    text = unicodedata.normalize("NFC", text).casefold().translate(str.maketrans(
        {"ä": "ae", "ö": "oe", "ü": "ue"}))
    return re.findall(r"[^\W_]+", text)


def unit(values):
    if not values or not isinstance(values, list) or not all(type(v) in (float, int) for v in values):
        raise ValueError("Ungültiger Vektor")
    length = math.hypot(*values)
    if not length or not math.isfinite(length):
        raise ValueError("Leerer oder nicht endlicher Vektor")
    return [v / length for v in values]


def closure(req, ids):
    found = dict.fromkeys(ids)
    queue = list(found)
    for key in queue:
        for dep in req[key]["requires"]:
            if dep not in found:
                found[dep] = None
                queue.append(dep)
    return queue


class Catalog:
    def __init__(self, sha, data, docs, files):
        self.sha, self.req = sha, data["requirements"]
        self.lines, self.links, self.texts = {}, {k: [] for k in self.req}, {}
        self.gaps = []
        parents = data["parents"]
        for table in ("symbols", "files"):
            for name, ids in data[table].items():
                path = name.rsplit("#", 1)[0] if table == "symbols" else name
                if path not in files:
                    self.gaps.append("Pfad fehlt: " + path)
                if not isinstance(ids, list):
                    raise ValueError("Liste der Bindungen fehlt")
                for key in ids:
                    self.links[key].append(name)
        for key, r in self.req.items():
            terms = r.get("keywords", [])
            if not isinstance(terms, list) or not all(isinstance(t, str) and t.strip() for t in terms):
                raise ValueError(key + " ungültige Suchwörter")
            if not isinstance(r["requires"], list) or not set(r["requires"]) <= self.req.keys():
                raise ValueError(key + " unbekannte Voraussetzung")
            owner, seen = r["owner"], set()
            while owner is not None:
                if owner in seen or owner not in parents:
                    raise ValueError(key + " Bereichskette unklar")
                seen.add(owner)
                owner = parents[owner]
            if not seen:
                raise ValueError(key + " Eigentümer fehlt")
            matches = []
            for n, line in enumerate(docs.get(r["ref"], "").splitlines(), 1):
                cell = line.strip().lstrip("|").strip()
                if re.match(re.escape(key) + r"(?=\s|\||$)", cell):
                    matches.append((n, cell[len(key):].strip(" |")))
            if len(matches) != 1 or not matches[0][1]:
                self.gaps.append(key + " in " + r["ref"] + " fehlt oder ist mehrdeutig")
                self.lines[key] = (0, "")
            else:
                self.lines[key] = matches[0]
            self.texts[key] = " ".join([key, r["owner"], *terms, self.lines[key][1]])
        for key, r in self.req.items():
            if key in closure(self.req, r["requires"]):
                raise ValueError(key + " zyklische Voraussetzung")
        self.words = {k: set(normalize(v)) for k, v in self.texts.items()}
        self.df = Counter(w for terms in self.words.values() for w in terms)
        self.tags = {k: [normalize(t) for t in [k, *r.get("keywords", [])]] for k, r in self.req.items()}
        self.tag_df = Counter(t for tags in self.tags.values() for t in set(map(tuple, tags)))

    def lexical(self, query):
        phrase = " " + " ".join(normalize(query)) + " "
        tokens = {w for w in normalize(query) if w not in STOP and len(w) >= 3}
        n = len(self.req)
        scores = {}
        for key, terms in self.words.items():
            if query.strip().casefold() == key.casefold() or query in self.links[key]:
                scores[key] = 100.0
                continue
            tags = self.tags[key]
            score = max((math.log(1 + n / self.tag_df[tuple(t)]) * (1.5 if len(t) == 1 else 2)
                         for t in tags if set(t) & tokens and " " + " ".join(t) + " " in phrase), default=0)
            # Zusammengesetzte Wörter können einen mehrteiligen Bezeichner enthalten.
            if any(len(tag) > 1 and len(tag[0]) >= 5 and " ".join(tag) + " " in phrase
                   for tag in tags):
                score += 4
            anchors = set(w for tag in tags for w in tag)
            # Namen und seltene Teilbegriffe in stabilen IDs bleiben bei langem Freitext sichtbar.
            score += math.fsum(math.log(1 + n / self.df[w]) for w in set(tags[0]) & tokens)
            parts = [score]
            for t in tokens:
                def match(w):
                    if w == t:
                        return 1.0
                    if min(len(w), len(t)) >= 5 and (w.startswith(t) or t.startswith(w)):
                        return .75
                    if min(len(w), len(t)) >= 6 and (w.endswith(t) or t.endswith(w)):
                        return .55
                    short = min(len(w), len(t))
                    if short >= 7 and w[:short-1] == t[:short-1]:
                        return .6
                    return 0
                parts.append(max((match(w) * math.log(1 + n / self.df[w]) * (1 if w in anchors else .45)
                              for w in terms if w not in STOP), default=0))
            score = math.fsum(parts)
            if score:
                scores[key] = score
        return scores

    def digest(self):
        raw = json.dumps(self.texts, sort_keys=True, ensure_ascii=False).encode()
        return hashlib.sha256(raw).hexdigest()

    def fulltext(self, query):
        """Lokaler Kurzzeitindex. Keine persistenten DB-Dateien oder Erweiterungen."""
        if sqlite3 is None:
            return None
        words = sorted(set(normalize(query)) - STOP)
        if not words:
            return []
        if len(words) > 128:
            raise ValueError("Zu viele Begriffe. Den Auftrag in Teilfragen aufteilen.")
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("PRAGMA temp_store=MEMORY")
            try:
                conn.execute("CREATE VIRTUAL TABLE doc USING fts5(id UNINDEXED, string)")
            except sqlite3.OperationalError as err:
                if "no such module" in str(err):
                    return None
                raise
            conn.executemany("INSERT INTO doc VALUES (?,?)",
                             ((k, " ".join(normalize(v))) for k, v in self.texts.items()))
            expr = " OR ".join('"' + word + '"' for word in words)
            return [r[0] for r in conn.execute(
                "SELECT id FROM doc WHERE doc MATCH ? ORDER BY rank,id", (expr,))]
        except sqlite3.Error as err:
            raise ValueError("Volltextsuche fehlgeschlagen") from err
        finally:
            conn.close()

    def rank(self, query, vectors=None):
        scores = self.lexical(query)
        if vectors is not None:
            if (not isinstance(vectors["model"], str) or not vectors["model"].strip()
                    or vectors["commit"] != self.sha or
                    vectors["digest"] != self.digest() or vectors["query"] != query or
                    vectors["docs"].keys() != self.req.keys()):
                raise ValueError("Vektoren passen nicht zu Modellangabe, Frage oder Stand")
            q = unit(vectors["vector"])
            for key, vec in vectors["docs"].items():
                cos = sum(a*b for a, b in zip(q, unit(vec), strict=True))
                if cos > .5:
                    scores[key] = scores.get(key, 0) + (cos - .5) * 8
        floor = min(1.0, .45 * math.log(1 + len(self.req)))
        threshold = max(floor, .3 * max(scores.values(), default=0))
        # Bei ähnlicher Evidenz den gemeinsamen Vertrag vor der Spezialisierung nennen.
        common = {dep for k in scores for dep in self.req[k]["requires"]
                  if scores[k] <= 1.15 * scores.get(dep, 0)}
        def priority(k):
            return scores[k] * (1.15 if k in common else 1)
        return sorted((k for k in scores if scores[k] >= threshold), key=lambda k: (-priority(k), k))

    def answer(self, query, limit=3, budget=4800, vectors=None, brief=False,
               *, keywords="", mode="index"):
        prompt = " ".join((query, keywords)).strip()
        exact = [k for k in self.req if k == query.strip() or query in self.links[k]]
        # Nur die ganze Frage oder ein expliziter Zusatzbegriff darf den Wortfilter
        # umgehen. So bleibt „can“ im Satz ein Stoppwort und C++ unterscheidbar von C#.
        terms = (query.strip(), *keywords.split())
        short = {term.casefold() for term in terms
                 if not any(len(w) >= 3 and w not in STOP for w in normalize(term))}
        tagged, matched = [], set()
        if short and not exact:
            for key, r in self.req.items():
                hits = short.intersection(t.strip().casefold() for t in r.get("keywords", []))
                if hits:
                    tagged.append(key)
                    matched.update(hits)
            if not keywords.strip():
                exact = tagged
        method = "index"
        ranked = None
        if not exact and mode == "auto" and vectors is None:
            words = " ".join(term for term in terms if term.casefold() not in matched)
            ranked, method = self.fulltext(words), "fts5"
        try:
            if exact:
                # Auch hier ungültige Caches melden, aber nie einen exakten Bezug verdrängen.
                if vectors is not None:
                    self.rank(prompt, vectors)
                ranked, method = exact, "direkt"
            elif ranked is None:
                method = "hybrid" if vectors is not None else "index"
                ranked = self.rank(prompt, vectors)
            if tagged and not exact:
                ranked = list(dict.fromkeys([*tagged, *ranked]))
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            if vectors is None:
                raise
            raise ValueError("Ungültige oder veraltete Vektordaten. Ohne Vektoren wiederholen.") from None
        direct = ranked[:limit]
        needed = closure(self.req, direct)
        gaps = self.gaps[:3]
        if len(self.gaps) > len(gaps):
            gaps.append(f"{len(self.gaps) - len(gaps)} weitere Lücken")
        if not direct:
            gaps.append("Kein belastbarer Treffer. Auftrag mit Eigentümer klären.")
        out = dict(stand=self.sha, suche=method, treffer=direct, weitere=len(ranked)-len(direct),
                   belege={}, offen=gaps, rest=len(needed))
        if brief:
            out["nachlesen"] = needed[len(direct):]
        for key in direct if brief else needed:
            r = self.req[key]
            line, text = self.lines[key]
            if not line:
                continue
            out["belege"][key] = dict(wer=r["owner"], wo=f'{r["ref"]}:{line}',
                                      folgt=r["requires"], kriterium=text)
            out["rest"] -= 1
            if len(dump(out)) > budget:
                del out["belege"][key]
                out["rest"] += 1
                break
        if len(dump(out)) > budget:
            raise ValueError("Kontext zu klein. Gezielt nach ID oder Ursprungsbeleg suchen.")
        return out


def dump(result):
    return json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("frage", nargs="?")
    parser.add_argument("--limit", type=int, choices=range(1, 11), default=3)
    parser.add_argument("--zeichen", type=int, default=4800)
    parser.add_argument("--kurz", action="store_true", help="Vererbte Kriterien nur als IDs vormerken")
    parser.add_argument("--begriffe", default="", help="Suchwörter zusätzlich zum unveränderten Auftrag")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--index", action="store_true", help="Gewichtete Wortsuche ohne SQLite")
    mode.add_argument("--export", action="store_true", help="Lokale Texte für einen optionalen Encoder")
    mode.add_argument("--vektoren", action="store_true", help="Lokale Vektoren als JSON von stdin")
    args = parser.parse_args()
    catalog = read(args.commit)
    if args.export:
        if catalog.gaps:
            raise ValueError(catalog.gaps[0])
        print(dump(dict(commit=args.commit, digest=catalog.digest(), docs=catalog.texts)))
        return 0
    if not args.frage or not args.frage.strip():
        parser.error("Suchtext oder --export erforderlich")
    vectors = None
    if args.vektoren:
        try:
            vectors = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"), object_pairs_hook=unique)
            if not isinstance(vectors, dict):
                raise ValueError("JSON-Objekt erforderlich")
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            raise ValueError("Ungültige oder veraltete Vektordaten. Ohne Vektoren wiederholen.") from None
    result = catalog.answer(args.frage, args.limit, args.zeichen, vectors, args.kurz,
                            keywords=args.begriffe, mode="index" if args.index else "auto")
    print(dump(result))
    return int(bool(result["offen"] or result["rest"] > len(result.get("nachlesen", []))))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.exit(main())
    except (OSError, KeyError, TypeError, AttributeError, ValueError, OverflowError,
            RecursionError, subprocess.CalledProcessError) as err:
        print(dump({"fehler": str(err), "weg": "Original und Auftrag beim Eigentümer prüfen"}))
        sys.exit(2)
