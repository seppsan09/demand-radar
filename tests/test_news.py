"""Tests fuer scripts/news.py ohne Netz: python -m unittest discover tests"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("news", ROOT / "scripts" / "news.py")
news = importlib.util.module_from_spec(spec)
spec.loader.exec_module(news)
TRIGGERS = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))["ausloeser"]

RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<item><title>BSI warnt vor KI-gest&#252;tzten Angriffen auf KMU</title>
<link>https://example.de/a?utm_source=rss&amp;id=7#top</link>
<pubDate>Thu, 03 Dec 2026 08:15:00 +0100</pubDate>
<description>&lt;p&gt;Kleine Firmen sind kaum vorbereitet.&lt;/p&gt;</description></item>
<item><title>Neues Smartphone vorgestellt</title><link>https://example.de/b</link>
<pubDate>Thu, 03 Dec 2026 09:00:00 GMT</pubDate><description>Mehr Kamera.</description></item>
<item><title>Ohne Link</title></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title type="html">E-Rechnung wird ab 2028 Pflicht f&#252;r alle</title>
<link rel="alternate" href="https://example.org/x"/><link rel="enclosure" href="https://example.org/x.jpg"/>
<published>2026-12-02T10:00:00Z</published><summary>Betriebe m&#252;ssen umstellen.</summary></entry>
<entry><title>BSI warnt vor KI-gest&#252;tzten Angriffen auf KMU</title>
<link href="https://other.org/same"/><updated>2026-12-03T11:00:00+01:00</updated></entry>
</feed>"""

RDF = b"""<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/">
<item><title>Fachkr&#228;ftemangel im Handwerk versch&#228;rft sich</title><link>https://rdf.example/1</link>
<dc:date>2026-12-01T07:00:00+01:00</dc:date></item></rdf:RDF>"""


class ParseTest(unittest.TestCase):
    def test_rss(self):
        items = news.parse_feed(RSS, "A", 220)
        self.assertEqual(len(items), 2)
        a = items[0]
        self.assertEqual(a["link"], "https://example.de/a?id=7")
        self.assertEqual(a["anriss"], "Kleine Firmen sind kaum vorbereitet.")
        self.assertEqual(a["datum"], "2026-12-03T07:15+00:00")
        self.assertIn("Sicherheit", news.match_triggers(a, TRIGGERS))
        self.assertEqual(news.match_triggers(items[1], TRIGGERS), [])

    def test_atom(self):
        items = news.parse_feed(ATOM, "B", 220)
        self.assertEqual(items[0]["link"], "https://example.org/x")
        self.assertEqual(items[1]["link"], "https://other.org/same")
        self.assertIn("Regulierung", news.match_triggers(items[0], TRIGGERS))

    def test_rdf(self):
        items = news.parse_feed(RDF, "C", 220)
        self.assertEqual(len(items), 1)
        self.assertIn("Knappheit", news.match_triggers(items[0], TRIGGERS))

    def test_kuerzen(self):
        self.assertTrue(news.clean("eins zwei drei vier", 10).endswith("…"))


class MergeTest(unittest.TestCase):
    def test_merge_und_woche(self):
        store = []
        fresh = news.parse_feed(RSS, "A", 220) + news.parse_feed(ATOM, "B", 220) + news.parse_feed(RDF, "C", 220)
        self.assertEqual(news.merge(store, fresh, "2026-12-04", TRIGGERS), 4)
        same = [m for m in store if m["titel"].startswith("BSI")][0]
        self.assertEqual(same["auch"], ["B"])
        # zweiter Lauf: nichts Neues
        self.assertEqual(news.merge(store, fresh, "2026-12-05", TRIGGERS), 0)
        view = news.week_view(store, "2026-12-05", 8, [], {"A": 2})
        self.assertEqual(view["anzahl"], 4)
        self.assertEqual(view["mit_ausloeser"], 3)
        self.assertEqual(view["meldungen"][0]["titel"][:3], "BSI")  # Ausloeser + zwei Quellen
        self.assertNotIn("anriss", view["meldungen"][-1])  # ohne Ausloeser nur Titel


if __name__ == "__main__":
    unittest.main()
