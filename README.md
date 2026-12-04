# demand-radar

Datensammlung für das Bedarfsradar: Jeden Sonntag holt ein GitHub-Workflow Zahlen zu Stellenanzeigen, Projektausschreibungen, öffentlichen Bekanntmachungen und Google-Suchtrends für die Begriffe in `config.json`. Der Montagslauf des Bedarfsradars liest `data/latest.json` und trägt auffällige Veränderungen als Fundstellen ein.

## Was gesammelt wird

**Stellenanzeigen** aus der Jobsuche der Bundesagentur für Arbeit, pro Begriff:
- `count`: Zahl der Treffer
- `median_age_days`, `share_older_60d`: Alter der Anzeigen in einer Stichprobe der ersten 100 Treffer. Viele alte Anzeigen deuten auf schwer zu besetzende Stellen hin.
- `top_employers`: häufigste Arbeitgeber in der Stichprobe

Die Jobsuche hat keine offizielle, dokumentierte Schnittstelle. Genutzt wird der öffentliche Zugang, den auch die Website verwendet ([Dokumentation der Community](https://github.com/bundesAPI/jobsuche-api)). Er kann sich ohne Vorwarnung ändern.

**Projektausschreibungen** aus der Projektbörse von [freelancermap](https://www.freelancermap.de/projekte), Deutschland, für die Begriffe unter `fm`:
- `count`: Treffer der ganzen Suche
- `sample`: Zahl der ausgewerteten Karten — die Trefferseite liefert ohne Javascript nur die erste Seite, also die rund 20 neuesten Ausschreibungen
- `neu_7d`: wie viele davon aus den letzten sieben Tagen stammen, also der Zufluss der Woche. Sind alle Karten jünger als sieben Tage und gibt es mehr Treffer als Karten, steht `gesaettigt` auf 1 und `neu_7d` ist nur eine Untergrenze.
- `anteil_remote`, `anteil_freiberuflich`: Anteil der Karten mit Remote-Angabe bzw. mit Vertragsart „Freiberuflich“ (es stehen auch Festanstellungen und Arbeitnehmerüberlassung dort)
- `top_auftraggeber`: häufigste Auftraggeber oder Vermittler in der Stichprobe

Diese Zahlen sagen etwas anderes als die Stellenanzeigen: Hier steht Bedarf, den Unternehmen einkaufen statt anstellen.

Die Suche dort ist unscharf — „Bauleitung“ trifft auch „Construction Manager“, „Architekt“ mischt Software- und Bauarchitekten. Absolutwerte sind deshalb zwischen Begriffen nicht vergleichbar; aussagekräftig ist die Veränderung je Begriff von Woche zu Woche.

freelancermap ist IT- und ingenieurlastig. Für die Pflege-, Wohn- und Vermieter-Nischen gibt es dort nichts zu holen (gemessen: 0 Treffer für „Abrechnung Pflegedienst“, „Servicewohnen“, „Pflegedokumentation“, „Immobilienverwalter“, „Ferienwohnung“, „Denkmalpflege“). Diese Nischen haben deshalb keine `fm`-Liste und bleiben bei Stellenanzeigen und Trends. Belegt sind derzeit zwölf Nischen mit 18 Begriffen.

Es gibt keine Schnittstelle und keinen Feed je Suchbegriff, gelesen wird die Trefferseite. `robots.txt` gibt sie für gewöhnliche Abrufer frei; gesperrt sind dort nur namentlich genannte SEO-, Archiv- und KI-Bots. Ein Abruf sind rund ein Megabyte und eine halbe Sekunde, dazwischen liegen drei Sekunden Pause — die ganze Phase dauert etwa eine Minute und kostet nichts. Der Seitenaufbau kann sich jederzeit ändern; findet das Skript die Trefferzahl nicht, steht eine Zeile in der Fehlerliste und der Lauf geht weiter.

**Bekanntmachungen öffentlicher Auftraggeber** aus dem [Bekanntmachungsservice des Bundes](https://oeffentlichevergabe.de), für die Begriffe unter `bk`:
- `count`: Verfahren der letzten sieben Tage, deren Titel oder Beschreibung den Begriff enthält
- `top_auftraggeber`: häufigste Vergabestellen
- `cpv`: häufigste CPV-Hauptgruppen der Treffer (45 Bau, 71 Architektur und Ingenieurwesen, 72 IT, 79 Unternehmensdienste, 85 Gesundheit und Soziales)
- `beispiel`, `fundstelle`: ein getroffener Verfahrenstitel und die Textstelle, an der der Begriff stand. Der Titel allein genügt nicht — der Begriff steckt meist in der Beschreibung, und dann sieht der Titel aus, als hätte er nichts mit dem Begriff zu tun.

Hier steht, was die öffentliche Hand einkauft — und zwar in genau den Nischen, für die die Projektbörse nichts hergibt: Pflege, Betreutes Wohnen, Denkmalpflege, Barrierefreiheit, Architektenleistungen. Gezählt werden nur Auftragsbekanntmachungen (`cn-`) und Vorinformationen (`pin-`), keine Zuschläge (`can-`): Zuschläge sagen, wer gewonnen hat, nicht was gebraucht wird. Nachträge tragen dieselbe `ContractFolderID` wie das Original, gezählt wird je Verfahren nur die höchste Fassung.

Die Schnittstelle ist offen und braucht keinen Schlüssel: `GET https://oeffentlichevergabe.de/api/notice-exports?pubDay=2026-12-02` liefert ein ZIP mit allen Bekanntmachungen eines Tages als eForms-XML, unter CC0. Geholt werden die sieben vollen Tage vor dem Lauf, rund 1300 Bekanntmachungen und 5 MB je Tag. Danach wird lokal gesucht — **weitere `bk`-Begriffe kosten deshalb keine einzige Abfrage.** Sie sollten aber eng genug sein: gesucht wird in Titel und Beschreibung des Verfahrens, nicht im ganzen Dokument (sonst trifft „3D“ Kennungen und Anhänge), und ein kurzer Stamm wie „Pflege“ trifft auch Grünpflege und Gewässerpflege.

Anders als die übrigen Quellen deckt diese nur öffentliche Auftraggeber ab. Unterschwellige Vergaben sind enthalten, anders als bei der EU-Datenbank TED.

**Google Trends** für Deutschland, Zeitraum 3 Monate, pro Begriff:
- `recent`: Mittel der letzten zwei vollen Wochen
- `baseline`: Mittel der acht Wochen davor
- `punkte`, `raster`: Zahl der Datenpunkte und ob Google tägliche oder wöchentliche Werte geliefert hat
- `ratio`: `recent / baseline`. Werte über 1,3 oder unter 0,7 gelten als auffällig.

Für ein Dreimonatsfenster liefert Google je nach Begriff rund 13 wöchentliche oder rund 90 tägliche Punkte. Zwei Wochen sind deshalb mal zwei und mal vierzehn Werte; das Skript erkennt das an der Zahl der Punkte. Ohne diese Unterscheidung verglich es bei täglichen Reihen zwei Tage mit acht Tagen, und ein einzelner Tag ohne Suchanfragen sah aus wie ein Einbruch. Zeilen aus Läufen vor dem 17.11.2026 haben `raster` nicht gefüllt und können davon betroffen sein.

Abgefragt werden pro Woche die Begriffe aller Fokus- und Kandidaten-Nischen sowie im Wechsel die Hälfte der beobachteten Nischen; pausierte Nischen gar nicht (siehe `status` in `config.json`). Zwischen den Anfragen liegen 25 Sekunden. Sperrt Google, werden die restlichen Begriffe der Woche übersprungen. Ein Wert von 0 nach deutlichem Interesse wird als `verdaechtig` markiert und nicht ausgewertet.

**Verwandte Suchanfragen** zu jedem Trends-Begriff, im selben Aufruf mitgeliefert:
- `rising`: Formulierungen, deren Interesse rund um den Begriff gerade wächst, mit Wachstumsrate oder `Breakout`
- `top`: der stabile Kern der Anfragen zum Thema

Gespeichert werden die zehn stärksten `rising`- und fünf stärksten `top`-Anfragen je Begriff. Sie zeigen, woran die Leute tatsächlich hängen, ohne dass man die Formulierung vorher erraten muss. In `latest.json` stehen sie unter `related_rising`, neue Anfragen zuerst; `neu` heißt, dass die Anfrage in keinem früheren Lauf vorkam. Über SerpApi gibt es sie nicht — dort stecken sie in einer zweiten, kostenpflichtigen Abfrage.

## Quelle der Trends-Daten

Ohne hinterlegten Schlüssel nutzt das Skript die Bibliothek `trendspyg`, die die Google-Trends-Seite über einen Browser abfragt. Von den Adressen der GitHub-Rechner sperrt Google diesen Weg nach wenigen Begriffen (HTTP 429, „unusual traffic"); der Rest der Woche wird dann übersprungen. In den Läufen von Oktober und November 2026 kamen so nur vier bis acht Begriffe pro Woche durch.

Ist das Geheimnis `SERPAPI_KEY` hinterlegt, läuft die Abfrage stattdessen über SerpApi — eine normale Schnittstelle ohne Browser, die nicht gesperrt wird. Jede erfolgreiche Abfrage zählt im Tarif; fehlgeschlagene zählen nicht.

Jeder Tarif hat neben dem Monatskontingent einen **Stundendurchsatz** (kostenlos 50, Starter 200, Developer 1000). Die Pause zwischen den Begriffen wird daraus berechnet, damit der Lauf nicht dagegen stößt. Ohne Angabe wird der kostenlose Tarif angenommen, also 50 pro Stunde und rund 76 Sekunden Pause. Bei einem anderen Tarif:

```bash
gh variable set SERPAPI_THROUGHPUT --body 200
```

`TRENDS_PAUSE` überschreibt die Rechnung, wenn du die Pause selbst setzen willst. Die überschlagene Laufzeit steht am Anfang der Trends-Phase im Protokoll; wird sie zu lang für das Zeitlimit des Workflows, steht ein Hinweis in `latest.json`.

Schlüssel hinterlegen:

```bash
gh secret set SERPAPI_KEY
```

Der kostenlose Tarif umfasst 250 Abfragen im Monat bei einer Durchsatzgrenze von 50 pro Stunde. Seit SB, AP, BW, BF, PA, AW, FM, SP und WEG aktiv beobachtet werden, laufen rund 51 Begriffe pro Woche: etwa 204 Abfragen in einem Monat mit vier Sonntagen, aber rund 255 in einem Monat mit fünf Sonntagen — der nächste ist Januar 2027. Das liegt über dem kostenlosen Kontingent; entweder muss der Tarif hoch (`SERPAPI_THROUGHPUT`) oder es müssen etwa zehn Begriffe weg. Ein manuell gestarteter Lauf zählt mit. Die Pause ergibt sich aus dem Stundendurchsatz (siehe oben), eine eigene `TRENDS_PAUSE` ist dafür nicht nötig.

Verwandte Suchanfragen sind über SerpApi eine **zweite** Abfrage je Begriff und verdoppeln damit den Verbrauch. Sie sind deshalb abgeschaltet, bis die Repository-Variable `SERPAPI_RELATED` auf `1` steht:

```bash
gh variable set SERPAPI_RELATED --body 1
```

## Nachrichten für den Ursache-Wirkungs-Agenten

Ein zweiter Workflow holt jeden Morgen (05:17 UTC) die Feeds aus `news.json` – heise, Golem, t3n, netzpolitik.org, Spiegel, Zeit Digital, tagesschau. Neue Meldungen landen in `data/news.jsonl`, einem rollierenden Fenster von 35 Tagen; dieselbe Meldung bei zwei Quellen wird einmal gespeichert und unter `auch` vermerkt.

`data/news_week.json` enthält die Meldungen der letzten acht Tage für den Montagslauf. Meldungen, deren Titel oder Anriss einen **Auslöser** trifft (Pflicht, Frist, Urteil, Förderung, Sicherheitslücke, Engpass, Reform …, siehe `ausloeser` in `news.json`), stehen vorn und haben einen Anriss; alle anderen nur den Titel, damit die Datei für die Auswertung klein bleibt. Die Auslöser sind Wortstämme und als Vorsortierung gedacht, nicht als Filter: Die Auswertung sieht alle Titel.

Die Auswertung selbst steht in `prompts/ursache-wirkung.md`: pro Ereignis Folgen, wer handeln muss, was fehlt und welche Idee passt, mit Gegenprobe gegen `data/latest.json`. Ideen ohne Echo in den Bedarfsdaten bleiben Hypothesen und bringen Vorschläge für neue Begriffe in `config.json` mit.

Die Feed-Adressen sind beim Anlegen nicht gegen die Quellen geprüft worden. Was nicht lädt, steht nach dem ersten Lauf unter `fehler` in `news_week.json`; der Lauf geht dann mit den übrigen Quellen weiter und wird nur rot, wenn keine einzige geliefert hat. Weitere Quellen: Eintrag in `feeds` ergänzen.

Lokal ohne Netz testen: `python -m unittest discover tests`, oder eine gespeicherte Feed-Datei mit `python scripts/news.py --datei feed.xml` durchsehen.

## Dateien

- `config.json`: Begriffe pro Nische, frei änderbar (`jobs`, `fm`, `bk`, `trends`)
- `scripts/collect.py`: Sammelskript
- `.github/workflows/collect.yml`: Zeitplan (Sonntag 18:00 UTC) und manueller Start
- `data/jobs_history.csv`, `data/fm_history.csv`, `data/bk_history.csv`, `data/trends_history.csv`, `data/related_history.csv`: Verlauf
- `data/latest.json`: letzter Lauf mit Veränderung gegenüber der Vorwoche und einer Fehlerliste
- `news.json`, `scripts/news.py`, `.github/workflows/news.yml`: tägliche Nachrichtensammlung
- `data/news.jsonl`, `data/news_week.json`: Meldungen der letzten 35 bzw. 8 Tage
- `prompts/ursache-wirkung.md`: Anleitung für die wöchentliche Auswertung
- `tests/test_news.py`: Tests der Nachrichtensammlung

## Manuell starten

Unter **Actions → Wöchentliche Datensammlung → Run workflow**. Mit der Option „Google Trends überspringen“ laufen nur die Stellen-, Projekt- und Bekanntmachungsabfragen, das dauert wenige Minuten.
