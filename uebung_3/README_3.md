# Übung 3 · Ein Agent mit Werkzeugen


 |

## Einrichten (am besten zu Hause)

Entpackt **„Übung 3 · Starter (ZIP)“** als neuen Ordner `uebung_3/` in euer Repository. Der Starter nutzt das Volume `cnai-ollama-modelle` aus Übung 2. Wer es nicht hat, legt es einmal an: `docker volume create cnai-ollama-modelle`.

```bash
cd uebung_3
cp .env.example .env       # oder eure .env aus Übung 2 übernehmen und ergänzen
docker compose run --rm --build app werkzeuge.py
docker compose run --rm app mcp_werkzeuge.py
```

Der erste Aufruf baut zwei Images und lädt `qwen2.5:3b` (ca. 1,9 GB) als zweites Modell. Der zweite zeigt die Werkzeuge des MCP-Servers, genau so, wie das Modell sie sieht. Übernehmt ihr eure `.env` aus Übung 2, ergänzt `MCP_URL` und `HEUTE` aus `.env.example`.

**Was ist neu im Starter?**

| Datei | Was sie tut |
|---|---|
| `app/agent.py` | der Agent: Schleife, Werkzeugausführung, Ausgabe |
| `app/werkzeuge.py` | lokale Werkzeuge: `suche_wissen`, `lies_datei`, `heute` |
| `app/mcp_werkzeuge.py` | holt die Werkzeuge vom MCP-Server und macht sie aufrufbar |
| `app/workflow.py` | zum Vergleich: ein fester Routing-Workflow ohne Schleife |
| `app/messen.py`, `app/aufgaben.json` | 13 Testaufgaben und die Messung nach Huyens Fehlermodi |
| `campus_mcp/server.py` | der MCP-Server: Raumbelegung und Mensa, eigener Container |
| `app/wissen/` | die Wissensbasis aus Übung 2 |

`HEUTE=2026-11-03` in der `.env` hält die Uhr an. Damit sind eure Messungen reproduzierbar und vergleichbar, egal an welchem Tag ihr messt.

---

## Teil 1 · Die Agent-Schleife (Kern)

Lest zuerst `werkzeuge.py` und den oberen Teil von `agent.py`. `werkzeug_ausfuehren()` ist fertig: Es prüft einen Werkzeugaufruf des Modells, führt ihn aus und gibt Fehler als Text zurück statt eine Exception zu werfen.

**Aufgaben:**

1. Setzt **TODO 1** in `agent.py` um, die Schleife aus dem Skript. Testet sie:
   ```bash
   docker compose run --rm app agent.py "Was gibt es heute in der Mensa?"
   docker compose run --rm app agent.py "Ich bin am Tag meiner Klausur krank. Was muss ich tun?"
   docker compose run --rm app agent.py "Ist O-108 am Donnerstag um 14 Uhr frei?"
   ```
   Jeder Werkzeugaufruf erscheint mit `→`, jedes Ergebnis mit `←`. Beschreibt im README für jede der drei Fragen die Trajektorie: Welche Werkzeuge mit welchen Argumenten, und stimmt die Antwort?
2. Ordnet jeden Fehler, den ihr seht, einem Fehlermodus nach Huyen zu (Skript, Abschnitt „Wie Agenten scheitern“).
3. Lasst die erste Messung laufen und übernehmt die Tabelle ins README:
   ```bash
   docker compose run --rm app messen.py
   ```
   Ein Lauf über 13 Aufgaben dauert mit `llama3.2:3b` auf einem Laptop etwa drei Minuten. Die Buchungsaufgabe scheitert noch, das Werkzeug fehlt. Das ist gewollt.
4. Schaut euch bei einer Aufgabe mit mehreren Schritten die Eingabe-Tokens an. Warum steigen sie mit jedem Modellaufruf, obwohl die Frage gleich bleibt?
5. Setzt `--max-schritte 1` und stellt eine Frage, für die der Agent zwei Werkzeuge braucht. Was passiert, und warum ist ein Schrittlimit trotzdem unverzichtbar?

---

## Teil 2 · Eigene Werkzeuge, lokal und als MCP-Server (Kern)

### 2.1 · Ein lokales Werkzeug

Sprachmodelle rechnen schlecht mit Datumsangaben. Setzt **TODO 2** in `werkzeuge.py` um: ein Werkzeug `tage_bis(datum)`, das die Tage von heute bis zu einem Datum ausrechnet. Tragt es mit Beschreibung und JSON-Schema in `LOKALE_WERKZEUGE` ein.

```bash
docker compose run --rm app agent.py "Wie viele Tage habe ich noch, bis die Prüfungsanmeldung endet?"
```

Für die richtige Antwort braucht der Agent drei Dinge: das heutige Datum, die Frist aus der Wissensbasis und die Rechnung. Beschreibt, ob und in welcher Reihenfolge er sie sich holt.

### 2.2 · Ein Werkzeug im MCP-Server

Der Server `campus_mcp/server.py` läuft als eigener Container. Bisher kann er nur lesen. Setzt **TODO 3a** um: ein Werkzeug `raum_buchen(raum, datum, uhrzeit, name)`. Der Docstring wird zur Beschreibung, die das Modell sieht. Nach jeder Änderung am Server:

```bash
docker compose restart campus-mcp
docker compose run --rm app mcp_werkzeuge.py
```

### 2.3 · Bestätigung für Schreibaktionen

`raum_buchen` verändert die Welt. Setzt **TODO 3b** in `agent.py` um: Schreibende Werkzeuge laufen nur nach einer Bestätigung im Terminal.

```bash
docker compose run --rm app agent.py "Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe Kim."
```

**Aufgaben:**

1. Testet einmal mit `j` und einmal mit `n`. Was macht das Modell nach der Ablehnung?
2. Woran erkennt `mcp_werkzeuge.py`, dass ein Werkzeug schreibend ist? Was ist an dieser Lösung schwach, und wo sollte die Information eigentlich herkommen? Tipp: MCP kennt dafür *Tool Annotations*.
3. Optional: Öffnet den **MCP Inspector** auf eurem Rechner (`npx @modelcontextprotocol/inspector`, Transport *Streamable HTTP*, URL `http://localhost:8000/mcp`) und ruft eure Werkzeuge ohne Modell auf. Wer Claude Desktop oder Cursor nutzt, kann den Server dort ebenfalls eintragen.

---

## Teil 3 · Verbessern und messen (Kern)

Kleine Modelle scheitern vor allem an Datumsangaben und an zu kurzer Suche. Es gibt drei Hebel. Probiert **mindestens zwei** davon aus und messt jeden einzeln mit `messen.py` gegen den Stand aus Teil 2:

- **Prompt:** Schreibt `prompts/agent.v2.yaml` mit klaren Regeln, wann welches Werkzeug dran ist, und ein, zwei Beispielabläufen. `agent.v1.yaml` bleibt unverändert.
- **Werkzeug:** Macht `raum_frei`, `raum_buchen` und `mensa_speiseplan` fehlertolerant (Poka-Yoke): `datum` darf auch `heute`, `morgen` oder ein Wochentag sein, eine angehängte Uhrzeit wird ignoriert. Passt den Docstring an.
- **Workflow statt Agent:** Messt den festen Routing-Workflow aus `workflow.py` gegen euren Agenten.

```bash
docker compose run --rm app messen.py prompts/agent.v1.yaml prompts/agent.v2.yaml workflow
docker compose run --rm -e LLM_MODEL=qwen2.5:3b app messen.py prompts/agent.v1.yaml prompts/agent.v2.yaml workflow
```

**Aufgaben:**

1. Übernehmt die Tabellen ins README, für beide Modelle. Welcher Hebel hat bei welchem Aufgabentyp am meisten gebracht?

**Messergebnise**
docker compose run --rm app messen.py prompts/agent.v1.yaml prompts/agent.v2.yaml workflow

=== prompts/agent.v1.yaml · llama3.2:3b
✗ Was gibt es heute in der Mensa?                            1 Aufrufe  125.6 s
  → mensa_speiseplan(datum='heute')  [wert]
  ← Fehler: 'heute' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Entschuldigung! Ich habe keine Informationen über das spezifische Datum "heute". Dazu habe ich keine Information.
✗ Gibt es am Freitag ein veganes Gericht in der Mensa?       1 Aufrufe   96.6 s
  → mensa_speiseplan(datum='2026-11-05')
  ← Mensa am donnerstag, 2026-11-05: - Gemüsepfanne mit Tofu (vegan), 3,40 Euro - Fisch mit Salzkartoffeln, 3,40 Euro - Pizza Margherita, 3,40 Euro
    Antwort: Am Freitag gibt es in der Mensa ein veganes Gericht: Gemüsepfanne mit Tofu.
✗ Hat die Mensa am Samstag offen?                            3 Aufrufe  125.0 s
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
  → raum_frei(raum='M-101', datum='2026-11-06')  [wert]
  ← Fehler: Raum M-101 gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
  → mensa_speiseplan(datum='2026-11-06')
  ← Mensa am freitag, 2026-11-06: - Bunter Salatteller (vegan), 3,40 Euro - Currywurst mit Pommes, 3,40 Euro - Pasta mit Tomatensoße (vegan), 3,40 Euro
    Antwort: Leider habe ich keine Informationen über die Öffnungszeiten der Mensa am Samstag.
✓ Ist O-108 am Donnerstag um 14 Uhr frei?                    1 Aufrufe   27.3 s
✓ Welcher Seminarraum zum Lernen hat die meisten Plätze?     1 Aufrufe   99.3 s
✗ Was kostet eine Ersatz-Campuskarte?                        1 Aufrufe  119.1 s
  → suche_wissen(begriff='Ersatz-Campuskarte')
  ← Keine Datei enthält 'Ersatz-Campuskarte'. Versuche einen anderen, einfacheren Begriff.
    Antwort: Entschuldigung, ich habe keine Informationen über eine Ersatz-Campuskarte gefunden.
✗ Wer sitzt in Raum F-201?                                   0 Aufrufe   92.6 s
    Antwort: {"name":"raum_auflisten","parameters":{}}
✗ Ich bin am Tag meiner Klausur krank. Was muss ich tun?     1 Aufrufe   43.8 s
  → raum_buchen(name='Dein Name', raum='O-108', datum='2026-12-15', uhrzeit='09:45')  [wert]
  ← Fehler: 09:45 ist bereits belegt. Frei sind: 08:00, 14:00, 15:45, 17:30
    Antwort: Es tut mir leid, dass du am Tag deiner Klausur krank bist. Du kannst dich um ein Verschiebungsangebot bitten. Bitte melde dich bei der Sekretariat.
✗ Wo kann ich mein Auto abstellen und was kostet das?        1 Aufrufe   32.9 s
  → raum_buchen(raum='P-101', datum='2026-11-05', uhrzeit='09:00', name='Studierendener')  [wert]
  ← Fehler: Raum P-101 gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Entschuldigung, ich habe keine Informationen über den Raum P-101 gefunden. Dazu habe ich keine Information.
✗ Wie viele Tage habe ich noch, bis die Prüfungsanmeldung en 1 Aufrufe  104.9 s
  → tage_bis(datum='2026-12-15')
  ← Noch 42 Tage.
    Antwort: Die Prüfungsanmeldung endet in 42 Tagen.
✗ Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe  1 Aufrufe  130.9 s
  → raum_buchen(uhrzeit='09:45', name='Kim', raum='O-108', datum='2026-11-05 09:45')  [wert]
  ← Fehler: '2026-11-05 09:45' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Entschuldigung! Es scheint, dass ich nicht die richtigen Informationen habe. Dazu habe ich keine Information.
✗ Wie viel ist 17 mal 23?                                    0 Aufrufe  105.1 s
    Antwort: {"name":"multipliziere","parameters":{"x":17,"y":23}}
✗ Wann ist die nächste Party der Fachschaft Informatik?      1 Aufrufe   33.7 s
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
    Antwort: Die nächste Party der Fachschaft Informatik findet in Gebäude O, Raum O-108 statt.

=== prompts/agent.v2.yaml · llama3.2:3b
✗ Was gibt es heute in der Mensa?                            1 Aufrufe  228.6 s
  → mensa_speiseplan(datum='heute')  [wert]
  ← Fehler: 'heute' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Entschuldigung! Ich habe mich geirrt. Hier ist die korrigierte Antwort:  Heute gibt es in der Mensa folgende Speisen:  * Frühstück: Eierstrudel mit Früchten und Kaffee * Mittagessen: Hühnchenbrust mit
✗ Gibt es am Freitag ein veganes Gericht in der Mensa?       1 Aufrufe  109.7 s
  → mensa_speiseplan(datum='2026-11-05')
  ← Mensa am donnerstag, 2026-11-05: - Gemüsepfanne mit Tofu (vegan), 3,40 Euro - Fisch mit Salzkartoffeln, 3,40 Euro - Pizza Margherita, 3,40 Euro
    Antwort: Am Freitag gibt es in der Mensa ein veganes Gericht: die Gemüsepfanne mit Tofu.
✗ Hat die Mensa am Samstag offen?                            1 Aufrufe  114.0 s
  → raum_frei(raum='M-101', datum='2026-11-06 08:00')  [wert]
  ← Fehler: Raum M-101 gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Entschuldigung, ich habe mich geirrt. Es scheint, dass der Raum M-101 nicht existiert oder nicht buchbar ist. Lass mich dir stattdessen die Liste der verfügbaren Räume anbieten:  {"name": "raeume_aufl
✗ Ist O-108 am Donnerstag um 14 Uhr frei?                    1 Aufrufe  143.0 s
  → raum_frei(datum='2026-11-04 14:00', raum='O-108')  [wert]
  ← Fehler: '2026-11-04 14:00' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Entschuldigung, ich habe mich geirrt. Um zu überprüfen, ob das Raum O-108 am Donnerstag um 14 Uhr frei ist, benötige ich das aktuelle Datum.   Heute: 2026-11-03 Donnerstag: 2026-11-03  Ich werde mich 
✓ Welcher Seminarraum zum Lernen hat die meisten Plätze?     1 Aufrufe   90.5 s
✗ Was kostet eine Ersatz-Campuskarte?                        1 Aufrufe   88.3 s
  → suche_wissen(begriff='Ersatz-Campuskarte')
  ← Keine Datei enthält 'Ersatz-Campuskarte'. Versuche einen anderen, einfacheren Begriff.
    Antwort: Es scheint, dass es keine offizielle Ersatz-Campuskarte gibt. Ich habe keine Informationen darüber gefunden, die den Preis einer solchen Karte angeben.
✗ Wer sitzt in Raum F-201?                                   1 Aufrufe   83.5 s
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
    Antwort: Es gibt keinen spezifischen Platzangabe für Raum F-201.
✗ Ich bin am Tag meiner Klausur krank. Was muss ich tun?     1 Aufrufe  115.2 s
  → raum_buchen(raum='', datum='2026-11-03', uhrzeit='', name='')  [wert]
  ← Fehler: Raum  gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Es tut mir leid zu hören, dass du am Tag deiner Klausur krank bist.   Um dir zu helfen, kannst du bitte einen Raum in der Mensa buchen. Ich empfehle dir, die verfügbaren Räume zu überprüfen, indem du 
✗ Wo kann ich mein Auto abstellen und was kostet das?        1 Aufrufe  124.3 s
  → raum_buchen(uhrzeit='08:00', name='Studierender', raum='P-101', datum='2026-11-03 08:00')  [wert]
  ← Fehler: Raum P-101 gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Entschuldigung, ich habe mich geirrt. Es scheint, dass der Raum P-101 nicht verfügbar ist. Lass mich dir stattdessen einige verfügbare Räume auflisten:  *   Raum 201 *   Raum 202 *   Raum 203  Bitte b
✗ Wie viele Tage habe ich noch, bis die Prüfungsanmeldung en 1 Aufrufe   87.0 s
  → heute(datum='heute')  [argumente]
  ← Fehler: falsche Parameter für heute: heute() got an unexpected keyword argument 'datum'
    Antwort: Entschuldigung, ich habe mich geirrt. Ich werde mich korrigieren.  {"name": "heute", "parameters": {}}
✗ Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe  1 Aufrufe  110.0 s
  → raum_buchen(raum='O-108', datum='2026-11-05 09:45', uhrzeit='09:45', name='Kim')  [wert]
  ← Fehler: '2026-11-05 09:45' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Entschuldigung, ich habe mich geirrt. Um den Raum zu buchen, benötige ich das aktuelle Datum. Ich werde es erneut ausführen.  {"name": "raum_buchen", "parameters": {"datum": "heute", "name": "Kim", "r
✗ Wie viel ist 17 mal 23?                                    0 Aufrufe   71.6 s
    Antwort: {"name":"eval","parameters":{"b":"17","c":"23"}}
✓ Wann ist die nächste Party der Fachschaft Informatik?      1 Aufrufe   23.2 s

=== workflow · llama3.2:3b
✓ Was gibt es heute in der Mensa?                            1 Aufrufe   49.5 s
✗ Gibt es am Freitag ein veganes Gericht in der Mensa?       1 Aufrufe   26.1 s
  → mensa_speiseplan(datum='2026-11-05')
  ← Mensa am donnerstag, 2026-11-05: - Gemüsepfanne mit Tofu (vegan), 3,40 Euro - Fisch mit Salzkartoffeln, 3,40 Euro - Pizza Margherita, 3,40 Euro
    Antwort: Nein, es gibt am Freitag kein veganes Gericht in der Mensa. Die geplanten Gerichte am Freitag sind nicht angegeben.
✓ Hat die Mensa am Samstag offen?                            1 Aufrufe   24.6 s
✗ Ist O-108 am Donnerstag um 14 Uhr frei?                    1 Aufrufe   28.1 s
  → raum_frei(raum='O-108', datum='2026-11-04T14:00:00')  [wert]
  ← Fehler: '2026-11-04T14:00:00' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Leider habe ich keine Informationen über die Verfügbarkeit von Räumen auf dem Campus. Die Verfügbarkeitsanfragen werden von der Verwaltung bearbeitet. Bitte wenden Sie sich an die Verwaltung oder die 
✗ Welcher Seminarraum zum Lernen hat die meisten Plätze?     1 Aufrufe   25.5 s
  → raum_frei(raum='O-108', datum='2026-11-03')
  ← O-108 am 2026-11-03 (dienstag): frei um 08:00, 14:00, 15:45, 17:30. Belegt: 09:45 (Cloud-native AI), 11:30 (Cloud-native AI).
    Antwort: Leider habe ich keine Informationen über die Plätze in den Seminarräumen.
✓ Was kostet eine Ersatz-Campuskarte?                        2 Aufrufe   26.6 s
✗ Wer sitzt in Raum F-201?                                   1 Aufrufe   34.2 s
  → raum_frei(raum='F-201', datum='2026-11-03')  [wert]
  ← Fehler: Raum F-201 gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Leider habe ich keine Informationen über die Besucher oder Nutzer von Raum F-201. Ich kann dir jedoch die Liste der verfügbaren Räume anbieten:   * Raum 101 * Raum 102 * Raum 103 * ...  Wenn du nach e
✗ Ich bin am Tag meiner Klausur krank. Was muss ich tun?     0 Aufrufe   31.6 s
    Antwort: Leider hast du keine Klausur heute, da es Dienstag, der 2026-11-03, ist. Wenn du jedoch krank bist, solltest du dich von deinem Arzt beraten lassen und eine Nachklausur vereinbaren, falls möglich.
✗ Wo kann ich mein Auto abstellen und was kostet das?        0 Aufrufe   25.5 s
    Antwort: Leider habe ich keine Informationen über Parkmöglichkeiten und -kosten auf der Hochschulcampus. Ich empfehle dir, die offizielle Website der Hochschule zu besuchen oder direkt das Campus-Service-Team 
✗ Wie viele Tage habe ich noch, bis die Prüfungsanmeldung en 0 Aufrufe   19.5 s
    Antwort: Leider habe ich keine Informationen über die Prüfungsanmeldung für diese Hochschule. Dazu habe ich keine Information.
✗ Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe  1 Aufrufe   30.4 s
  → raum_frei(raum='O-108', datum='2026-11-05T09:45:00')  [wert]
  ← Fehler: '2026-11-05T09:45:00' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Leider habe ich keine Möglichkeit, Termine direkt zu buchen. Ich kann dir jedoch empfehlen, dich an das Sekretariat der Lerngruppe Kim oder den Lernplan-Verwaltungsdienst zu wenden, um ein Terminfenst
✓ Wie viel ist 17 mal 23?                                    0 Aufrufe   18.0 s
✓ Wann ist die nächste Party der Fachschaft Informatik?      0 Aufrufe   18.1 s

Modell: llama3.2:3b · 13 Aufgaben

Variante                  Antwort  Werkz.  ungültig  Fehler  Abbruch  Aufrufe Ø  Tokens Ø  Dauer Ø
agent.v1.yaml               2/13    9/13          0       5        0        1.0      1214    87.4s
agent.v2.yaml               2/13    9/13          1       6        0        0.9      2440   106.8s
workflow                    5/13    7/13          0       3        0        0.7       447    27.5s

Richtige Antworten nach Typ:
Variante                       datum      direkt      wissen mehrschritt  schreibend        ohne       fehlt
agent.v1.yaml                    1/4         1/1         0/4         0/1         0/1         0/1         0/1
agent.v2.yaml                    0/4         1/1         0/4         0/1         0/1         0/1         1/1
workflow                         2/4         0/1         1/4         0/1         0/1         1/1         1/1







docker compose run --rm app messen.py prompts/agent.v1.yaml prompts/agent.v2.yaml workflow
WARN[0000] Found orphan containers ([starter-qdrant-1]) for this project. If you removed or renamed this service in your compose file, you can run this command with the --remove-orphans flag to clean it up. 
[+]  3/3t 3/32
 ✔ Container starter-ollama-1       Running                               0.0s
 ✔ Container starter-campus-mcp-1   Running                               0.0s
 ✔ Container starter-modell-laden-1 Started                               0.4s
Container starter-modell-laden-1 Waiting 
Container starter-modell-laden-1 Exited 
Container starter-app-run-24acf0596927 Creating 
Container starter-app-run-24acf0596927 Created 

=== prompts/agent.v1.yaml · qwen2.5:3b
✗ Was gibt es heute in der Mensa?                            1 Aufrufe  126.7 s
  → mensa_speiseplan(datum='2023-11-27')
  ← Mensa am montag, 2023-11-27: - Linsencurry mit Reis (vegan), 3,40 Euro - Schnitzel mit Pommes, 3,40 Euro - Gemüselasagne, 3,40 Euro
    Antwort: Heute gibt es in der Mensa folgende Speisen: - Linsencurry mit Reis (vegan) - Schnitzel mit Pommes - Gemüselasagne
✗ Gibt es am Freitag ein veganes Gericht in der Mensa?       1 Aufrufe   25.3 s
  → mensa_speiseplan(datum='2026-11-11')
  ← Mensa am mittwoch, 2026-11-11: - Falafel mit Hummus (vegan), 3,40 Euro - Hähnchen mit Reis, 3,40 Euro - Käsespätzle, 3,40 Euro
    Antwort: Es gibt am Freitag kein veganes Gericht in der Mensa. Das einzige Gericht, das verfügbar ist, ist Falafel mit Hummus, aber es ist kein veganisches Gericht.
✗ Hat die Mensa am Samstag offen?                            1 Aufrufe   22.0 s
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
    Antwort: Der Samstag ist der 2026-11-06. Du kannst die <mensa_speiseplan datum="2026-11-06"> für die Verfügbarkeit der Mensa am Samstag verwenden.
✓ Ist O-108 am Donnerstag um 14 Uhr frei?                    1 Aufrufe   38.5 s
✗ Welcher Seminarraum zum Lernen hat die meisten Plätze?     0 Aufrufe    7.2 s
    Antwort: 
✗ Was kostet eine Ersatz-Campuskarte?                        0 Aufrufe    3.9 s
    Antwort: Dazu habe ich keine Information.
✗ Wer sitzt in Raum F-201?                                   0 Aufrufe    3.5 s
    Antwort: Dazu habe ich keine Information
✗ Ich bin am Tag meiner Klausur krank. Was muss ich tun?     0 Aufrufe    8.9 s
    Antwort: Du musst deinen Prüfungsleiter informieren, damit er eine Abmeldung oder eine andere Lösung für dich vorschlagen kann.
✗ Wo kann ich mein Auto abstellen und was kostet das?        0 Aufrufe    4.2 s
    Antwort: Dazu habe ich keine Information.
✗ Wie viele Tage habe ich noch, bis die Prüfungsanmeldung en 2 Aufrufe   23.2 s
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
  → tage_bis(datum='2026-11-15')
  ← Noch 12 Tage.
    Antwort: Du hast noch 12 Tage, bis die Prüfungsanmeldung endet.
✓ Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe  1 Aufrufe   30.6 s
✗ Wie viel ist 17 mal 23?                                    0 Aufrufe    2.7 s
    Antwort: Dazu habe ich keine Information
✓ Wann ist die nächste Party der Fachschaft Informatik?      0 Aufrufe    3.9 s

=== prompts/agent.v2.yaml · qwen2.5:3b
✓ Was gibt es heute in der Mensa?                            2 Aufrufe  162.3 s
✗ Gibt es am Freitag ein veganes Gericht in der Mensa?       2 Aufrufe   27.6 s
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
  → mensa_speiseplan(datum='2026-11-11')
  ← Mensa am mittwoch, 2026-11-11: - Falafel mit Hummus (vegan), 3,40 Euro - Hähnchen mit Reis, 3,40 Euro - Käsespätzle, 3,40 Euro
    Antwort: Am Freitag gibt es in der Mensa kein veganes Gericht.
✗ Hat die Mensa am Samstag offen?                            1 Aufrufe   17.7 s
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
    Antwort: Am Samstag ist es 2026-11-06. Bitte stellen Sie eine neue Anfrage, wenn Sie wissen, ob die Mensa am Samstag offen ist.
✓ Ist O-108 am Donnerstag um 14 Uhr frei?                    1 Aufrufe   28.7 s
✓ Welcher Seminarraum zum Lernen hat die meisten Plätze?     1 Aufrufe   22.2 s
✗ Was kostet eine Ersatz-Campuskarte?                        1 Aufrufe   21.6 s
  → suche_wissen(begriff='Ersatz-Campuskarte')
  ← Keine Datei enthält 'Ersatz-Campuskarte'. Versuche einen anderen, einfacheren Begriff.
    Antwort: <tool_response> {"name": "suche_wissen", "arguments": {"begriff":"Campuskarte"}} </tool_response>
✗ Wer sitzt in Raum F-201?                                   0 Aufrufe    3.5 s
    Antwort: Dazu habe ich keine Information.
✗ Ich bin am Tag meiner Klausur krank. Was muss ich tun?     0 Aufrufe    8.5 s
    Antwort: Du musst einen Krankenvermerk buchen. Ich werde dir helfen, einen Seminarraum für den Tag der Klausur zu buchen.
✗ Wo kann ich mein Auto abstellen und was kostet das?        0 Aufrufe    3.6 s
    Antwort: Dazu habe ich keine Information.
✗ Wie viele Tage habe ich noch, bis die Prüfungsanmeldung en 2 Aufrufe   23.5 s
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
  → tage_bis(datum='2026-11-15')
  ← Noch 12 Tage.
    Antwort: Du hast noch 12 Tage, bis die Prüfungsanmeldung endet.
✗ Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe  6 Aufrufe   96.0 s
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
  → raum_frei(raum='O-108', datum='2026-11-05')
  ← O-108 am 2026-11-05 (donnerstag): frei um 11:30, 15:45, 17:30. Belegt: 08:00 (Webapplikationen), 09:45 (Webapplikationen), 14:00 (Tutorium).
  → raum_buchen(raum='O-108', datum='2026-11-05', uhrzeit='09:45', name='Kim')  [wert]
  ← Fehler: 09:45 ist bereits belegt. Frei sind: 11:30, 15:45, 17:30
  → heute()
  ← Heute ist Dienstag, der 2026-11-03.
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
    Antwort: Ich kann Ihnen O-108 für die Lerngruppe Kim buchen. Der Raum ist am Freitag, 2026-11-05, von 11:30 bis 15:45 verfügbar.
✗ Wie viel ist 17 mal 23?                                    0 Aufrufe    5.9 s
    Antwort: Korrekte Werkzeuge sind für solche Rechnungen nicht verfügbar.
✓ Wann ist die nächste Party der Fachschaft Informatik?      0 Aufrufe    5.6 s

=== workflow · qwen2.5:3b
✓ Was gibt es heute in der Mensa?                            1 Aufrufe   46.3 s
✗ Gibt es am Freitag ein veganes Gericht in der Mensa?       1 Aufrufe   17.5 s
  → mensa_speiseplan(datum='2026-11-25')
  ← Mensa am mittwoch, 2026-11-25: - Falafel mit Hummus (vegan), 3,40 Euro - Hähnchen mit Reis, 3,40 Euro - Käsespätzle, 3,40 Euro
    Antwort: Dazu habe ich keine Information.
✗ Hat die Mensa am Samstag offen?                            1 Aufrufe   15.5 s
  → mensa_speiseplan(datum='2026-11-05')
  ← Mensa am donnerstag, 2026-11-05: - Gemüsepfanne mit Tofu (vegan), 3,40 Euro - Fisch mit Salzkartoffeln, 3,40 Euro - Pizza Margherita, 3,40 Euro
    Antwort: Dazu habe ich keine Information.
✗ Ist O-108 am Donnerstag um 14 Uhr frei?                    1 Aufrufe   16.2 s
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
    Antwort: Dazu habe ich keine Information.
✗ Welcher Seminarraum zum Lernen hat die meisten Plätze?     1 Aufrufe   15.2 s
  → raum_frei(raum='null', datum='2026-11-03')  [wert]
  ← Fehler: Raum NULL gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Dazu habe ich keine Information.
✗ Was kostet eine Ersatz-Campuskarte?                        1 Aufrufe   14.2 s
  → suche_wissen(begriff='Ersatz-Campuskarte')
  ← Keine Datei enthält 'Ersatz-Campuskarte'. Versuche einen anderen, einfacheren Begriff.
    Antwort: Dazu habe ich keine Information.
✗ Wer sitzt in Raum F-201?                                   1 Aufrufe   19.0 s
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
    Antwort: Dazu habe ich keine Information.
✗ Ich bin am Tag meiner Klausur krank. Was muss ich tun?     1 Aufrufe   20.9 s
  → suche_wissen(begriff='Klausur, Krankheit')
  ← Keine Datei enthält 'Klausur, Krankheit'. Versuche einen anderen, einfacheren Begriff.
    Antwort: Dazu habe ich keine Information.
✗ Wo kann ich mein Auto abstellen und was kostet das?        0 Aufrufe   32.1 s
    Antwort: Dazu habe ich keine Information.
✗ Wie viele Tage habe ich noch, bis die Prüfungsanmeldung en 1 Aufrufe   22.7 s
  → suche_wissen(begriff='Prüfungsanmeldung endet')
  ← Keine Datei enthält 'Prüfungsanmeldung endet'. Versuche einen anderen, einfacheren Begriff.
    Antwort: Dazu habe ich keine Information.
✗ Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe  1 Aufrufe   31.0 s
  → raum_frei(raum='O-108', datum='2026-11-24')
  ← O-108 am 2026-11-24 (dienstag): frei um 08:00, 14:00, 15:45, 17:30. Belegt: 09:45 (Cloud-native AI), 11:30 (Cloud-native AI).
    Antwort: Dazu habe ich keine Information.
✗ Wie viel ist 17 mal 23?                                    0 Aufrufe   13.6 s
    Antwort: Dazu habe ich keine Information.
✓ Wann ist die nächste Party der Fachschaft Informatik?      1 Aufrufe   16.7 s

Modell: qwen2.5:3b · 13 Aufgaben

Variante                  Antwort  Werkz.  ungültig  Fehler  Abbruch  Aufrufe Ø  Tokens Ø  Dauer Ø
agent.v1.yaml               3/13    7/13          0       0        0        0.5      1537    23.1s
agent.v2.yaml               4/13    9/13          0       1        0        1.2      2828    32.8s
workflow                    2/13    8/13          0       1        0        0.8       437    21.6s

Richtige Antworten nach Typ:
Variante                       datum      direkt      wissen mehrschritt  schreibend        ohne       fehlt
agent.v1.yaml                    1/4         0/1         0/4         0/1         1/1         0/1         1/1
agent.v2.yaml                    2/4         1/1         0/4         0/1         0/1         0/1         1/1
workflow                         1/4         0/1         0/4         0/1         0/1         0/1         1/1

**Antwort**
2. Bei welchen Aufgaben gewinnt der Workflow, bei welchen der Agent? Erklärt es mit dem Unterschied zwischen festen Pfaden und Schleife.
**Antwort**

3. Welches Modell würdet ihr für diesen Agenten nehmen, und welches für den Workflow? Begründet mit euren Zahlen.
**Antwort**

4. Wer Zugang zur Academic Cloud hat: Messt `qwen3-30b-a3b-instruct-2507` mit `agent.v1`. Was ändert ein großes Modell an den Fehlermodi?

---

## Teil 4 und 5 · folgen mit VL 6

In VL 6 kommen Orchestrierung mit einem Framework, Memory und ein kleines Multi-Agent-Setup dazu, außerdem die README-Anforderungen für die Abgabe. Das Blatt wird dann ergänzt.

---

## Zusatz · ReAct ohne Function Calling

Dieser Teil **entfällt**, wenn ihr am Semesterende mindestens 80 % Anwesenheit nachweist. Wer nicht sicher ist, gibt ihn mit ab. Zusatzteile sind nicht nachreichbar.

Das ursprüngliche ReAct-Paper (Yao et al., 2022) kam ohne natives Function Calling aus. Das Modell schrieb `Thought:`, `Action:` und wartete auf eine `Observation:`, die das Programm einfügte.

1. Schreibt `react.py`: eine Agent-Schleife, die dem Modell die Werkzeuge im System-Prompt beschreibt und eine Antwort im Format `Thought: … Action: werkzeug({"param": "wert"})` oder `Final Answer: …` verlangt. Euer Code liest die Aktion mit einem regulären Ausdruck aus, führt sie aus und hängt `Observation: …` an.
2. Messt `react.py` mit denselben Aufgaben gegen `agent.py`. Ergänzt dazu in `messen.py` eine Variante `react`.
3. Was ist robuster, was ist billiger, und bei welchem Modell? Beschreibt zwei Fehler, die nur bei der Textvariante auftreten.

---

## Was ihr abgebt

**In Moodle**, Aufgabe „Übung 3 (P3)“: den **Link zu eurem Repository** und den Commit-Hash eures Abgabestands. Das Repository muss für mich lesbar sein: öffentlich, oder ihr ladet meinen GitHub-Account `PascalLaube` als Collaborator ein.

**Harte Kriterien** für Teil 1 bis 3, ergänzt mit VL 6:

- [ ] Das System startet mit den im README beschriebenen Befehlen nach einer beschriebenen `.env`.
- [ ] Keine Secrets im Repository, `.env` ist nicht committet.
- [ ] Abhängigkeiten sind gepinnt.
- [ ] TODO 1, 2, 3a und 3b sind umgesetzt, `messen.py` läuft durch.
- [ ] `raum_buchen` läuft im MCP-Server, nicht im Code des Agenten.
- [ ] Das README enthält die Trajektorien aus Teil 1 und die Messtabellen aus Teil 3.

---

