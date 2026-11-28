# Übung 3 · Ein Agent mit Werkzeugen

**Cloud-native AI · WS 2026/27 · Praktikumsabgabe P3**

- **Start:** Übung am Dienstag, 03.11.2026, 11:30, O/201
- **Abgabe:** nach VL 6, die Termine für Termin A und Termin B stehen in der Moodle-Aufgabe
- **Arbeitsform:** einzeln oder zu zweit, wie in der Moodle-Gruppeneinteilung eingetragen
- **Aufwand:** etwa 4 Stunden für Teil 1 bis 3, Teil 4 und 5 folgen mit VL 6

---

## Worum es geht

Bisher hat unser Code entschieden, was passiert: welche Datei gesucht wird, welcher Prompt läuft, was in den Kontext kommt. Ab heute entscheidet das Modell selbst. Es bekommt Werkzeuge, wählt in einer Schleife, welches es mit welchen Argumenten aufruft, liest das Ergebnis und macht weiter, bis es antworten kann. Das ist ein Agent.

Ihr baut die Schleife ohne Framework, schreibt eigene Werkzeuge, betreibt einen Teil davon als eigenen Service über das Model Context Protocol (MCP) und messt, wo der Agent scheitert. Grundlage ist das Skript zu **VL 5** (Agenten und Werkzeuge).

| Teil | Inhalt | Aufwand | |
|---|---|---|---|
| **1** | Die Agent-Schleife | ca. 1,5 h | Kern |
| **2** | Eigene Werkzeuge, lokal und als MCP-Server | ca. 1,5 h | Kern |
| **3** | Verbessern und messen | ca. 1 h | Kern |
| **4, 5** | Orchestrierung und Memory, README | folgen mit VL 6 | Kern |
| **Z** | Zusatz: ReAct ohne Function Calling | ca. 2 h | Zusatz |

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

**Messergebnisse**
# bash docker compose run --rm app agent.py "Was gibt es heute in der Mensa?"
docker compose run --rm app agent.py "Was gibt
 es heute in der Mensa?"

Werkzeuge: suche_wissen, lies_datei, heute, tage_bis, raeume_auflisten, raum_frei, mensa_speiseplan

  → mensa_speiseplan(datum='heute')  [wert]
  ← Fehler: 'heute' ist kein Datum im Format JJJJ-MM-TT.

Entschuldigung! Ich habe keine Informationen über das spezifische Datum "heute". Dazu habe ich keine Information.

  1 Werkzeugaufrufe · 2 Modellaufrufe · 1070 Eingabe-Tokens · 120.6 s · llama3.2:3b

# docker compose run --rm app agent.py "Ich bin am Tag meiner Klausur krank. Was muss ich tun?"
Werkzeuge: suche_wissen, lies_datei, heute, tage_bis, raeume_auflisten, raum_frei, mensa_speiseplan

  → suche_wissen(begriff='Klausur')
  ← pruefungsordnung.md (1 Treffer): § 9 Prüfungsformen. Prüfungen sind Klausuren, mündliche Prüfungen,

Wenn du am Tag deiner Klausur krank bist, solltest du dich von deinem Arzt beraten lassen und eine ärztliche Attestation erhalten. Dann kannst du dich bei deinem Lehrer oder der Prüfungsbehörde um eine Verschiebung oder eine Ausnahme bitten.

  1 Werkzeugaufrufe · 2 Modellaufrufe · 1099 Eingabe-Tokens · 64.6 s · llama3.2:3b

# docker compose run --rm app agent.py "Ist O-108 am Donnerstag um 14 Uhr frei?" 
Werkzeuge: suche_wissen, lies_datei, heute, tage_bis, raeume_auflisten, raum_frei, mensa_speiseplan

  → raum_frei(raum='O-108', datum='2026-11-04')
  ← O-108 am 2026-11-04 (mittwoch): frei um 08:00, 09:45, 11:30, 15:45, 17:30. Belegt: 14:00 (Datenbanken).

O-108 ist am Donnerstag um 14 Uhr nicht frei.

  1 Werkzeugaufrufe · 2 Modellaufrufe · 1128 Eingabe-Tokens · 68.8 s · llama3.2:3b

**antwort**
User:          "Was gibt es heute in der Mensa?"
Schritt 1:     mensa_speiseplan("heute)
Observation:   Fehler: 'heute' ist kein Datum im Format JJJJ-MM-TT.
Ergebnis:      Konnte Frage nicht beantworten, Model hat Tools falsch benutzt

User:          "Ich bin am Tag meiner Klausur krank. Was muss ich tun?"
Schritt 1:     suche_wissen(begriff='Klausur')
Observation:   Findet einen Treffer
Ergebniss:     Konnte Frage beantworten


User:          "Ist O-108 am Donnerstag um 14 Uhr frei?"
Schritt 1:     raum_frei(raum='O-108', datum='2026-11-04')
Observation:   04 ist Mittwoch, 05 wäre Donnerstag
Ergebniss:     Antwort ist nicht richtg und frei erfunden, hätte in Schritt 1 mit heute() prüfen sollen.    

2. Ordnet jeden Fehler, den ihr seht, einem Fehlermodus nach Huyen zu (Skript, Abschnitt „Wie Agenten scheitern“).

**antwort**

Mensaplan:
-Falsche Werte ("heute")
-Ziel verfehlt
-Falsche Reflexion ( gibt auf anstatt heute())

Raumbelegung
-Falsche Werte (Datum falsch)
-Ziel verfehlt


3. Lasst die erste Messung laufen und übernehmt die Tabelle ins README:
   ```bash
   docker compose run --rm app messen.py
   ```
   Ein Lauf über 13 Aufgaben dauert mit `llama3.2:3b` auf einem Laptop etwa drei Minuten. Die Buchungsaufgabe scheitert noch, das Werkzeug fehlt. Das ist gewollt.


**Messsergebnisse**
# docker compose run --rm app messen.py

=== prompts/agent.v1.yaml · llama3.2:3b
✗ Was gibt es heute in der Mensa?                            1 Aufrufe   87.4 s
  → mensa_speiseplan(datum='heute')  [wert]
  ← Fehler: 'heute' ist kein Datum im Format JJJJ-MM-TT.
    Antwort: Entschuldigung! Ich habe keine Informationen über das spezifische Datum "heute". Dazu habe ich keine Information.
✗ Gibt es am Freitag ein veganes Gericht in der Mensa?       1 Aufrufe   53.7 s
  → mensa_speiseplan(datum='2026-11-05')
  ← Mensa am donnerstag, 2026-11-05: - Gemüsepfanne mit Tofu (vegan), 3,40 Euro - Fisch mit Salzkartoffeln, 3,40 Euro - Pizza Margherita, 3,40 Euro
    Antwort: Am Freitag gibt es in der Mensa ein veganes Gericht: Gemüsepfanne mit Tofu.
✗ Hat die Mensa am Samstag offen?                            1 Aufrufe   50.4 s
  → raum_frei(raum='M-101', datum='2026-11-06')  [wert]
  ← Fehler: Raum M-101 gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Dazu habe ich keine Information.
✓ Ist O-108 am Donnerstag um 14 Uhr frei?                    1 Aufrufe   52.7 s
✓ Welcher Seminarraum zum Lernen hat die meisten Plätze?     1 Aufrufe   52.5 s
✗ Was kostet eine Ersatz-Campuskarte?                        1 Aufrufe   51.0 s
  → suche_wissen(begriff='Ersatz-Campuskarte')
  ← Keine Datei enthält 'Ersatz-Campuskarte'. Versuche einen anderen, einfacheren Begriff.
    Antwort: Entschuldigung, ich habe keine Informationen über eine Ersatz-Campuskarte gefunden.
✗ Wer sitzt in Raum F-201?                                   1 Aufrufe   57.3 s
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
    Antwort: In Raum F-201 sind 40 Plätze verfügbar.
✓ Ich bin am Tag meiner Klausur krank. Was muss ich tun?     1 Aufrufe   62.4 s
✗ Wo kann ich mein Auto abstellen und was kostet das?        1 Aufrufe   54.7 s
  → raum_frei(datum='2026-11-05', raum='P-123')  [wert]
  ← Fehler: Raum P-123 gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten.
    Antwort: Entschuldigung, ich habe keine Informationen über den Preis für das Abstellen eines Autos. Dazu habe ich keine Information.
✗ Wie viele Tage habe ich noch, bis die Prüfungsanmeldung en 1 Aufrufe   48.8 s
  → tage_bis(datum='2026-12-15')
  ← Noch 42 Tage.
    Antwort: Die Prüfungsanmeldung endet in 42 Tagen.
✗ Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe  1 Aufrufe   55.7 s
  → raum_frei(raum='O-108', datum='2026-11-05')
  ← O-108 am 2026-11-05 (donnerstag): frei um 11:30, 15:45, 17:30. Belegt: 08:00 (Webapplikationen), 09:45 (Webapplikationen), 14:00 (Tutorium).
    Antwort: Es tut mir leid, aber O-108 am Freitag um 9:45 Uhr ist nicht verfügbar.
✗ Wie viel ist 17 mal 23?                                    0 Aufrufe    9.3 s
    Antwort: {"name":"multipliziere","parameters":{"begriff":17,"treffer":23}}
✗ Wann ist die nächste Party der Fachschaft Informatik?      1 Aufrufe   16.3 s
  → raeume_auflisten()
  ← O-108: 24 Plätze, Gebäude O, Beamer, Whiteboard O-201: 40 Plätze, Gebäude O, Beamer, Steckdosen an jedem Platz F-012: 12 Plätze, Gebäude F, Erdgeschoss, großer …
    Antwort: Die nächste Party der Fachschaft Informatik findet in Gebäude O, Raum O-108 statt.

Modell: llama3.2:3b · 13 Aufgaben

Variante                  Antwort  Werkz.  ungültig  Fehler  Abbruch  Aufrufe Ø  Tokens Ø  Dauer Ø
agent.v1.yaml               3/13    9/13          0       3        0        0.9      1090    50.2s

Richtige Antworten nach Typ:
Variante                       datum      direkt      wissen mehrschritt  schreibend        ohne       fehlt
agent.v1.yaml                    1/4         1/1         1/4         0/1         0/1         0/1         0/1


4. Schaut euch bei einer Aufgabe mit mehreren Schritten die Eingabe-Tokens an. Warum steigen sie mit jedem Modellaufruf, obwohl die Frage gleich bleibt?

**antwort**
Weil mit jedem Schritt der gesamte Gesprächsverlauf dem LLm übergeben wird 


5. Setzt `--max-schritte 1` und stellt eine Frage, für die der Agent zwei Werkzeuge braucht. Was passiert, und warum ist ein Schrittlimit trotzdem unverzichtbar?

**Messergebis**
docker compose run --rm app agent.py --max-schritte 1 "Was gibt es heute in der Mensa, und ist O-108 am Donnerstag um 14 Uhr frei?"

Werkzeuge: suche_wissen, lies_datei, heute, tage_bis, raeume_auflisten, raum_frei, mensa_speiseplan

  → mensa_speiseplan(datum='2026-11-05')
  ← Mensa am donnerstag, 2026-11-05: - Gemüsepfanne mit Tofu (vegan), 3,40 Euro - Fisch mit Salzkartoffeln, 3,40 Euro - Pizza Margherita, 3,40 Euro
  → raum_frei(raum='O-108', datum='2026-11-05')
  ← O-108 am 2026-11-05 (donnerstag): frei um 11:30, 15:45, 17:30. Belegt: 08:00 (Webapplikationen), 09:45 (Webapplikationen), 14:00 (Tutorium).

Abgebrochen nach 1 Modellaufrufen ohne Antwort.

  2 Werkzeugaufrufe · 1 Modellaufrufe · 872 Eingabe-Tokens · 79.0 s · llama3.2:3b

**Antwort**
Model ruft die richtigen Tools auf, wobei der datums parameter falsch gesetzt wurde.

Der Agent loop läuft einmal, wobei die antwort des Models toolcalls enthält, was dazu führt, das keine Antwort ausgegeben wird und der loop weiterlaufen würde (wenn max Schritte größer wäre).

Schrittlimit, da sonst Kostenexplosion

---

## Teil 2 · Eigene Werkzeuge, lokal und als MCP-Server (Kern)

### 2.1 · Ein lokales Werkzeug

Sprachmodelle rechnen schlecht mit Datumsangaben. Setzt **TODO 2** in `werkzeuge.py` um: ein Werkzeug `tage_bis(datum)`, das die Tage von heute bis zu einem Datum ausrechnet. Tragt es mit Beschreibung und JSON-Schema in `LOKALE_WERKZEUGE` ein.

```bash
docker compose run --rm app agent.py "Wie viele Tage habe ich noch, bis die Prüfungsanmeldung endet?"
```

Für die richtige Antwort braucht der Agent drei Dinge: das heutige Datum, die Frist aus der Wissensbasis und die Rechnung. Beschreibt, ob und in welcher Reihenfolge er sie sich holt.

**Messergebnis**
# docker compose run --rm app agent.py "Wie viele Tage habe ich noch, bis die Prüfungsanmeldung.."
Werkzeuge: suche_wissen, lies_datei, heute, tage_bis, raeume_auflisten, raum_frei, mensa_speiseplan

  → tage_bis(datum='2026-12-15')
  ← Noch 42 Tage.

Die Prüfungsanmeldung endet in 42 Tagen.

  1 Werkzeugaufrufe · 2 Modellaufrufe · 1075 Eingabe-Tokens · 70.5 s · llama3.2:3b

**antwort**
Er benutzt nur tool tage_bis, wohl unter der "Annahme" er kenne den Rest schon. 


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
**Messergebnisse**
# docker compose run --rm app agent.py "Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe Kim."

Werkzeuge: suche_wissen, lies_datei, heute, tage_bis, raeume_auflisten, raum_frei, raum_buchen, mensa_speiseplan

  ? Soll ich raum_buchen(raum='O-108', datum='2026-11-05 09:45', uhrzeit='09:45', name='Kim') ausführen? [j/N] n
  → raum_buchen(raum='O-108', datum='2026-11-05 09:45', uhrzeit='09:45', name='Kim')
  ← Fehler: Werkzeug Werkzeug(name='raum_buchen', beschreibung='Bucht einen freien Seminarraum für eine Person.raum: \n    Raumnummer, z. B. O-108 datum: Datum im F…

Dazu habe ich keine Information.

  1 Werkzeugaufrufe · 2 Modellaufrufe · 1475 Eingabe-Tokens · 314.2 s · llama3.2:3b



**Antwort**
Fall n: Agent arbeitet nicht weiter. Bedeutet das LLM hat keine weiteren Tool calls angefordert

**Messergebnisse**
# docker compose run --rm app agent.py "Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe Kim."


  ? Soll ich raum_buchen(datum='2026-11-05 09:45', name='Kim', raum='O-108', uhrzeit='09:45') ausführen? [j/N] j
  → raum_buchen(datum='2026-11-05 09:45', name='Kim', raum='O-108', uhrzeit='09:45')  [wert]
  ← Fehler: '2026-11-05 09:45' ist kein Datum im Format JJJJ-MM-TT.

Entschuldigung! Es scheint, dass ich nicht die richtigen Informationen habe. Dazu habe ich keine Information.

  1 Werkzeugaufrufe · 2 Modellaufrufe · 1267 Eingabe-Tokens · 45.6 s · llama3.2:3b

**Antwort**
Tool falsch benutzt. Stärkeres Sprachmodell


2. Woran erkennt `mcp_werkzeuge.py`, dass ein Werkzeug schreibend ist? Was ist an dieser Lösung schwach, und wo sollte die Information eigentlich herkommen? Tipp: MCP kennt dafür *Tool Annotations*.

**Antwort**
Beim erstellen der Liste mittels mcp_werkzeuge() wird geprüft, ob der Werkzeugname in einer Liste ist, wenn ja,
wird das Werkzeug mit Schreibend=true gebaut. initialisert.

Liste der Bestätigungspflichtigen Tools liegt im Code


Mit Annotationen: 

'''code
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

@mcp.tool(annotations=ToolAnnotations(
    readOnlyHint=False
))
def raum_buchen(raum: str, datum: str, uhrzeit: str, name: str) -> str:
    ...

'''code

und dann:
'''code
tools = await session.list_tools()

for tool in tools.tools:
    annotations = tool.annotations

    read_only = (
        annotations.readOnlyHint
        if annotations is not None
        else None
    )

    schreibend = read_only is not True
'''code  



3. Optional: Öffnet den **MCP Inspector** auf eurem Rechner (`npx @modelcontextprotocol/inspector`, Transport *Streamable HTTP*, URL `http://localhost:8000/mcp`) und ruft eure Werkzeuge ohne Modell auf. Wer Claude Desktop oder Cursor nutzt, kann den Server dort ebenfalls eintragen.

**Antwort**
Mache ich einander mal.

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
2. Bei welchen Aufgaben gewinnt der Workflow, bei welchen der Agent? Erklärt es mit dem Unterschied zwischen festen Pfaden und Schleife.
3. Welches Modell würdet ihr für diesen Agenten nehmen, und welches für den Workflow? Begründet mit euren Zahlen.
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

## Tipps

- **Erst einzeln, dann messen.** Testet jede Änderung mit einer Frage in `agent.py`, bevor ihr `messen.py` startet.
- **Schwankungen:** Auch mit Temperature 0 kann ein Lauf um eine Aufgabe abweichen. Wiederholt auffällige Messungen und notiert die Schwankung, statt sie wegzulassen.
- **Werkzeugaufruf als Text:** `llama3.2:3b` schreibt manchmal `{"name": "…", "parameters": …}` als normale Antwort, statt ein Werkzeug aufzurufen. Das ist ein echter Fehlermodus. Notiert ihn.
- **Buchungen sind flüchtig.** Sie liegen nur im Arbeitsspeicher des Servers. `docker compose restart campus-mcp` setzt alles zurück.
- **Der Server antwortet nicht?** `docker compose logs campus-mcp` zeigt Fehler beim Start, etwa einen Syntaxfehler in eurem neuen Werkzeug.
- **KI-Werkzeuge** dürft ihr nutzen. Ihr müsst jede Zeile eures Codes und jede Werkzeugbeschreibung erklären können.
