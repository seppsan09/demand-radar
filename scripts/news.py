"""Nachrichtensammlung fuer den Ursache-Wirkungs-Agenten.

Holt die Feeds aus news.json, haengt neue Meldungen an data/news.jsonl an
(rollierendes Fenster, aeltere Meldungen fallen heraus) und schreibt die
Meldungen der letzten Tage nach data/news_week.json. Die Auswertung - Ereignis,
Folgen, wer handeln muss, was fehlt, welche Idee - macht nicht dieses Skript,
sondern der woechentliche Lauf nach prompts/ursache-wirkung.md.

Ohne Netz testbar: `python scripts/news.py --datei feed.xml` liest eine lokale
Feed-Datei statt der Quellen und zeigt die erkannten Meldungen.
"""

from __future__ import annotations

import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
STORE = DATA / "news.jsonl"
WEEK = DATA / "news_week.json"
UA = "demand-radar/1.0 (+https://github.com/seppsan09/demand-radar)"
JAHR = re.compile(r"\bab (?:dem )?(?:\d{1,2}\.\s*)?(?:januar|februar|märz|april|mai|juni|juli|august|september|oktober|november|dezember)?\s*20\d\d\b")


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def child(el: ET.Element, name: str) -> ET.Element | None:
    for c in el:
        if local(c.tag) == name:
            return c
    return None


def text_of(el: ET.Element | None) -> str:
    if el is None:
        return ""
    return "".join(el.itertext())


def clean(raw: str, limit: int | None = None) -> str:
    s = re.sub(r"<[^>]+>", " ", html.unescape(raw or ""))
    s = re.sub(r"\s+", " ", html.unescape(s)).strip()
    if limit and len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0] + " …"
    return s


def norm_link(url: str) -> str:
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query) if not k.lower().startswith(("utm_", "wt_", "from"))]
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/"), urlencode(query), ""))


def parse_date(raw: str) -> datetime | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        d = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def parse_feed(xml_bytes: bytes, source: str, limit: int) -> list[dict]:
    """RSS 2.0, RSS 1.0 (RDF) und Atom."""
    root = ET.fromstring(xml_bytes)
    items = [e for e in root.iter() if local(e.tag) in ("item", "entry")]
    out = []
    for it in items:
        title = clean(text_of(child(it, "title")))
        link = ""
        for c in it:
            if local(c.tag) != "link":
                continue
            if c.get("href"):  # Atom
                if c.get("rel", "alternate") == "alternate":
                    link = c.get("href")
                    break
            elif (c.text or "").strip():
                link = c.text.strip()
                break
        if not link:
            guid = child(it, "guid")
            if guid is not None and (guid.text or "").startswith("http"):
                link = guid.text.strip()
        when = None
        for name in ("pubdate", "published", "updated", "date"):
            when = parse_date(text_of(child(it, name)))
            if when:
                break
        summary = ""
        for name in ("description", "summary", "content", "encoded"):
            summary = text_of(child(it, name))
            if summary.strip():
                break
        if not title or not link:
            continue
        out.append({
            "titel": title,
            "link": norm_link(link),
            "quelle": source,
            "datum": when.astimezone(timezone.utc).isoformat(timespec="minutes") if when else None,
            "anriss": clean(summary, limit),
        })
    return out


def match_triggers(item: dict, triggers: dict[str, list[str]]) -> list[str]:
    hay = f"{item['titel']} {item['anriss']}".lower()
    hits = [cat for cat, stems in triggers.items() if any(s in hay for s in stems)]
    if JAHR.search(hay) and "Regulierung" not in hits:
        hits.append("Regulierung")
    return hits


def title_key(t: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]+", "", t.lower())


def load_store() -> list[dict]:
    if not STORE.exists():
        return []
    return [json.loads(l) for l in STORE.read_text(encoding="utf-8").splitlines() if l.strip()]


def merge(store: list[dict], fresh: list[dict], today: str, triggers: dict) -> int:
    links = {m["link"] for m in store}
    titles = {title_key(m["titel"]): m for m in store}
    added = 0
    for item in fresh:
        if item["link"] in links:
            continue
        key = title_key(item["titel"])
        if key in titles:  # dieselbe Meldung bei zwei Quellen
            other = titles[key]
            if item["quelle"] not in other.setdefault("auch", []) and item["quelle"] != other["quelle"]:
                other["auch"].append(item["quelle"])
            continue
        item["gesehen"] = today
        item["ausloeser"] = match_triggers(item, triggers)
        store.append(item)
        links.add(item["link"])
        titles[key] = item
        added += 1
    return added


def week_view(store: list[dict], today: str, days: int, errors: list[str], stats: dict) -> dict:
    start = (datetime.fromisoformat(today) - timedelta(days=days - 1)).date().isoformat()
    recent = [m for m in store if m["gesehen"] >= start]
    # Neueste zuerst, dann stabil: Meldungen mit Ausloeser vorn, darunter die von
    # mehreren Quellen gebrachten.
    recent.sort(key=lambda m: m["datum"] or m["gesehen"], reverse=True)
    recent.sort(key=lambda m: (not m["ausloeser"], -len(m.get("auch", []))))
    meldungen = []
    for m in recent:
        row = {"titel": m["titel"], "quelle": m["quelle"], "datum": (m["datum"] or m["gesehen"])[:10], "link": m["link"]}
        if m.get("auch"):
            row["auch"] = m["auch"]
        if m["ausloeser"]:
            row["ausloeser"] = m["ausloeser"]
            row["anriss"] = m["anriss"]
        meldungen.append(row)
    return {
        "stand": today,
        "zeitraum": [start, today],
        "anzahl": len(meldungen),
        "mit_ausloeser": sum(1 for m in recent if m["ausloeser"]),
        "quellen": stats,
        "fehler": errors,
        "meldungen": meldungen,
    }


def main() -> int:
    cfg = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
    limit = cfg.get("max_anriss", 220)

    if len(sys.argv) == 3 and sys.argv[1] == "--datei":
        items = parse_feed(Path(sys.argv[2]).read_bytes(), "Datei", limit)
        for it in items:
            print(match_triggers(it, cfg["ausloeser"]), it["datum"], it["titel"])
        print(f"{len(items)} Meldungen")
        return 0

    import requests  # erst hier, damit der Dateitest ohne requests laeuft

    today = datetime.now(timezone.utc).date().isoformat()
    session = requests.Session()
    session.headers["User-Agent"] = UA
    fresh, errors, stats = [], [], {}
    for feed in cfg["feeds"]:
        try:
            r = session.get(feed["url"], timeout=30)
            r.raise_for_status()
            items = parse_feed(r.content, feed["name"], limit)
            stats[feed["name"]] = len(items)
            fresh.extend(items)
            if not items:
                errors.append(f"{feed['name']}: Feed geladen, aber keine Meldungen erkannt")
        except Exception as e:  # noqa: BLE001
            stats[feed["name"]] = 0
            errors.append(f"{feed['name']}: {str(e).splitlines()[0][:200]}")

    DATA.mkdir(exist_ok=True)
    store = load_store()
    added = merge(store, fresh, today, cfg["ausloeser"])
    cutoff = (datetime.fromisoformat(today) - timedelta(days=cfg.get("fenster_tage", 35))).date().isoformat()
    store = [m for m in store if m["gesehen"] >= cutoff]
    store.sort(key=lambda m: (m["gesehen"], m["datum"] or ""))
    STORE.write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in store), encoding="utf-8")

    view = week_view(store, today, cfg.get("woche_tage", 8), errors, stats)
    WEEK.write_text(json.dumps(view, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"{added} neue Meldungen, {len(store)} im Fenster, {view['mit_ausloeser']} der Woche mit Ausloeser")
    for e in errors:
        print("Fehler:", e)
    # Rot nur, wenn keine einzige Quelle geliefert hat.
    return 1 if fresh == [] else 0


if __name__ == "__main__":
    sys.exit(main())
