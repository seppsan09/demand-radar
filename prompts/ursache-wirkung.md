# Ursache-Wirkungs-Auswertung (wöchentlich)

Eingabe: `data/news_week.json` aus diesem Repository. Meldungen mit `ausloeser` stehen vorn und haben einen Anriss; alle anderen nur den Titel. `auch` heißt: mehrere Quellen haben die Meldung gebracht.

## Vorgehen

1. **Auswählen.** Geh alle Meldungen durch, auch die ohne Auslöser. Wähle höchstens 8 Ereignisse, die neuen Handlungsdruck für eine abgrenzbare Gruppe erzeugen: eine Pflicht mit Stichtag, ein Urteil, eine neue Bedrohung, eine Förderung, eine Knappheit, ein Umbruch. Fasse Meldungen zum selben Ereignis zusammen. Überspringe reine Produktneuheiten, Personalien, Quartalszahlen und Politikstreit ohne Folge für Betriebe oder Haushalte.
2. **Kette pro Ereignis.** Beantworte für jedes ausgewählte Ereignis:
   - **Was ist passiert?** Ein Satz, mit Quelle (Link) und Datum.
   - **Was folgt daraus?** Folgen erster Ordnung (direkt) und zweiter Ordnung (die Reaktion auf die Reaktion).
   - **Wer muss jetzt handeln?** Eine konkrete Gruppe, so eng wie möglich. Größenangaben nur, wenn sie in einer Quelle stehen; sonst „Größe offen“.
   - **Was fehlt ihnen?** Know-how, Zeit, Personal oder ein bezahlbares Werkzeug.
   - **Was könnte Sebastian anbieten?** Service, Produkt oder Mischform, mit dem Baustein, der wiederverwendet wird (chroma.digital-Scanner, CareMap/Pflegedaten, Furnify3D-3D-Pipeline, UX- und Prototyping-Kompetenz, KI-Implementierung, Erfahrung als Vermieter und Denkmalsanierer). Kein Baustein passt → so sagen.
3. **Gegenprobe.** Prüfe jede Idee gegen `data/latest.json` (Stellen, Projekte, Bekanntmachungen, Trends, verwandte Suchanfragen) und die Fundstellen des Bedarfsradars. Steht dort ein Echo, nenne es. Steht dort keins, markiere die Idee als **Hypothese** und schlage zwei bis drei Begriffe für `config.json` vor, mit denen der Radar das Echo ab nächster Woche messen kann.
4. **Bewerten.** Je 1–5: Dringlichkeit (Stichtag, Schaden), Zahlungsbereitschaft, Wiederverwendung eines Bausteins, Zugang zu den ersten 10 Kunden, Abstand zur Konkurrenz.

## Ausgabe

- Eine Tabelle aller ausgewählten Ereignisse: Ereignis · Gruppe · Idee · Echo ja/nein · Summe der Bewertung.
- Für die besten drei eine Ideen-Karte: Auslöser, Problem, Lösung, Erlösmodell, Startkosten, Kanäle, Warum Sebastian, Kleinster Test.
- Eine Liste vorgeschlagener neuer Begriffe für `config.json`, nach Nische.

## Grenzen

- Nur Fakten aus den Meldungen und den Daten des Repositorys; Vermutungen als solche kennzeichnen.
- Sicherheitsideen nur als passive Prüfung öffentlich sichtbarer Informationen oder mit schriftlichem Auftrag des Inhabers; keine Angebote für aktive Tests fremder Systeme.
