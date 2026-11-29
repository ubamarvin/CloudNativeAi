# Übung 3 – Cloud Native AI
## Ein Agent mit Werkzeugen

### Teil 1 – Die Agent-Schleife

#### 1.1 Implementierung

In `app/agent.py` wurde TODO 1 umgesetzt. Die Agent-Schleife ruft das Sprachmodell auf, führt angeforderte Werkzeuge aus und gibt deren Ergebnisse an das Modell zurück.

Die Schleife endet, sobald das Modell eine Antwort ohne Werkzeugaufruf liefert oder das Limit von sechs Modellaufrufen erreicht ist.

#### 1.2 Test 1 – Mensa

**Frage:** Was gibt es heute in der Mensa?

**Verwendetes Modell:** `llama3.2:3b`

**Trajektorie:**

1. Der Agent ruft `mensa_speiseplan(datum="heute")` auf.
2. Das Werkzeug meldet: `Fehler: 'heute' ist kein Datum im Format JJJJ-MM-TT.`
3. Der Agent versucht keine Korrektur und antwortet, dass er keine Informationen zum heutigen Speiseplan hat.

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 1 |
| Modellaufrufe | 2 |
| Eingabe-Tokens | 940 |
| Dauer | 24,8 Sekunden |
| Antwort korrekt? | Nein |

**Fehleranalyse:**

Der Agent hat das richtige Werkzeug ausgewählt, aber ein falsches Datumsformat verwendet. Statt das Werkzeug `heute()` aufzurufen, hat er direkt `"heute"` als Argument übergeben.

Obwohl das Werkzeug einen Fehler zurückgegeben hat, hat das Modell keinen weiteren Versuch unternommen.

**Fehlermodi nach Huyen:** Fehler bei den Werkzeugargumenten und fehlende Fehlerkorrektur.

#### 1.3 Test 2 – Prüfungsunfähigkeit


**Frage:** Ich bin am Tag meiner Klausur krank. Was muss ich tun?

**Verwendetes Modell:** `llama3.2:3b`

**Trajektorie:**

1. Der Agent ruft `suche_wissen(begriff="Klausur")` auf.
2. Das Werkzeug findet einen Treffer in `pruefungsordnung.md` zu den Prüfungsformen.
3. Der Agent sucht nicht weiter und antwortet, dass man ein ärztliches Attest benötigt und damit die Klausur ablegen könne.

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 1 |
| Modellaufrufe | 2 |
| Eingabe-Tokens | 969 |
| Dauer | 16,6 Sekunden |
| Antwort korrekt? | Nein |

**Fehleranalyse:**

Der Agent hat zwar das richtige Werkzeug ausgewählt, aber nach einem zu allgemeinen Begriff gesucht. Dadurch hat er nicht die passenden Informationen zur Prüfungsunfähigkeit gefunden.

Statt eine weitere Suche durchzuführen, hat er eine falsche Antwort gegeben.

**Fehlermodi nach Huyen:** Unzureichende Informationssuche und fehlerhafte Antwort auf Basis unpassender Informationen.

#### 1.4 Test 3 – Raumbelegung

**Frage:** Ist O-108 am Donnerstag um 14 Uhr frei?

**Verwendetes Modell:** `llama3.2:3b`

**Trajektorie:**

1. Der Agent ruft `raum_frei(raum="O-108", datum="2026-11-04")` auf.
2. Das Werkzeug meldet, dass O-108 am Mittwoch, dem 04.11.2026, um 14 Uhr belegt ist.
3. Der Agent antwortet, dass O-108 am Donnerstag um 14 Uhr nicht frei ist.

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 1 |
| Modellaufrufe | 2 |
| Eingabe-Tokens | 998 |
| Dauer | 7,8 Sekunden |
| Antwort korrekt? | Nicht zuverlässig, da falscher Tag geprüft |

**Fehleranalyse:**

Der Agent hat das richtige Werkzeug gewählt, aber das falsche Datum übergeben. Er hat Mittwoch statt Donnerstag überprüft. Obwohl das Werkzeug ausdrücklich „mittwoch“ zurückgegeben hat, hat der Agent den Fehler nicht erkannt.

**Fehlermodi nach Huyen:** Fehlerhafte Werkzeugargumente und fehlende Überprüfung des Werkzeugergebnisses.   

#### 1.5 Aufgabe 3 – Erste Messung

Für die erste Messung wurde der Agent mit dem Modell `llama3.2:3b` und dem Prompt `agent.v1.yaml` getestet.

Ausgeführt wurde:

```bash
docker compose run --rm app messen.py
```

**Messergebnisse (13 Aufgaben):**

| Variante | Antwort | Werkz. | ungültig | Fehler | Abbruch | Aufrufe Ø | Modell Ø | Tokens Ø | Dauer Ø |
|---|---|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 3/13 | 9/13 | 0 | 3 | 0 | 0,9 | 1,9 | 960 | 7,6 s |

**Richtige Antworten nach Aufgabentyp:**

| Variante | datum | direkt | wissen | mehrschritt | schreibend | ohne | fehlt |
|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 1/4 | 1/1 | 1/4 | 0/1 | 0/1 | 0/1 | 0/1 |

**Auswertung:**

Der Agent beantwortete nur 3 von 13 Aufgaben richtig. Bei 9 von 13 Aufgaben wurden die passenden Werkzeuge ausgewählt.

Besonders bei Datumsangaben und Wissensfragen gab es Probleme. Teilweise wurden falsche Argumente übergeben oder es wurde nicht ausreichend nach Informationen gesucht.

Die Buchungsaufgabe konnte noch nicht erfolgreich gelöst werden, da das Werkzeug `raum_buchen` erst in Teil 2 implementiert wird.

Diese Messung dient als Ausgangspunkt für die Verbesserungen in Teil 3.

#### 1.6 Aufgabe 4 – Eingabe-Tokens

**Testfrage:** Welches Datum ist heute und was gibt es an diesem Tag in der Mensa?

**Trajektorie:**

1. `heute()` → Dienstag, 03.11.2026
2. `mensa_speiseplan(datum="2026-11-05")` → Speiseplan für Donnerstag

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 2 |
| Modellaufrufe | 2 |
| Eingabe-Tokens gesamt | 1035 |
| Dauer | 10,6 Sekunden |
| Antwort korrekt? | Nein |

**Warum steigen die Eingabe-Tokens?**

Bei jedem Modellaufruf wird nicht nur die ursprüngliche Frage übergeben, sondern auch der bisherige Nachrichtenverlauf. Dazu gehören die bisherigen Werkzeugaufrufe und deren Ergebnisse.

Dadurch wird der Kontext mit jedem Schritt größer und das Modell benötigt mehr Eingabe-Tokens, obwohl die ursprüngliche Frage gleich bleibt.

**Beobachtung:** Der Agent hat zwei Werkzeuge aufgerufen, aber das falsche Datum für den Speiseplan verwendet. Die Ausgabe von `heute()` wurde nicht korrekt berücksichtigt.

#### 1.7 Aufgabe 5 – Schrittlimit

**Testfrage:** Welches Datum ist heute und was gibt es an diesem Tag in der Mensa?

**Befehl:**

```bash
docker compose run --rm app agent.py --max-schritte 1 "Welches Datum ist heute und was gibt es an diesem Tag in der Mensa?"
```

**Trajektorie:**

1. `heute()` → Dienstag, 03.11.2026
2. `mensa_speiseplan(datum="2026-11-05")` → Speiseplan für Donnerstag

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 2 |
| Modellaufrufe | 1 |
| Eingabe-Tokens | 735 |
| Dauer | 2,4 Sekunden |
| Abgebrochen? | Ja |

**Was passiert?**

Obwohl das Schrittlimit auf 1 gesetzt wurde, hat der Agent zwei Werkzeuge ausgeführt. Das liegt daran, dass das Limit die Modellaufrufe und nicht die Werkzeugaufrufe begrenzt.

Nach dem ersten Modellaufruf wurden beide Werkzeuge ausgeführt. Danach wurde die Schleife abgebrochen, bevor das Modell die Ergebnisse auswerten und eine endgültige Antwort formulieren konnte.

**Warum ist ein Schrittlimit wichtig?**

Ein Schrittlimit verhindert, dass ein Agent endlos Werkzeuge aufruft oder sich in einer Schleife festfährt. Außerdem begrenzt es den Ressourcenverbrauch und die Anzahl der Modellaufrufe.

## Teil 2 – Eigene Werkzeuge und MCP-Server

### 2.1 Lokales Werkzeug `tage_bis`

Ich habe in `werkzeuge.py` das Werkzeug `tage_bis(datum)` implementiert und in `LOKALE_WERKZEUGE` mit Beschreibung und JSON-Schema registriert.

Das Werkzeug berechnet die Tage zwischen dem heutigen Datum und einem angegebenen Datum. Dabei berücksichtigt es `HEUTE` aus der `.env`. Ungültige Datumsangaben werden als Fehlermeldung zurückgegeben.

**Testfrage:** Wie viele Tage habe ich noch, bis die Prüfungsanmeldung endet?

**Trajektorie:**

1. `tage_bis(datum="2026-11-10")`
2. Werkzeugergebnis: `Bis zum 2026-11-10 sind es noch 7 Tage.`
3. Antwort des Agenten: Die Prüfungsanmeldung endet in 7 Tagen am 10.11.2026.

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 1 |
| Modellaufrufe | 2 |
| Eingabe-Tokens | 1069 |
| Dauer | 17,3 Sekunden |

**Auswertung:**

Das Werkzeug hat die Datumsdifferenz korrekt berechnet. Der Agent hat allerdings weder `heute()` noch `suche_wissen()` verwendet.

Er hat direkt das Datum 10.11.2026 an `tage_bis()` übergeben, ohne die Prüfungsanmeldefrist aus der Wissensbasis abzurufen. Deshalb ist nicht nachgewiesen, dass die verwendete Frist richtig ist.

Eine zuverlässigere Vorgehensweise wäre, zuerst die Anmeldefrist mit `suche_wissen()` zu ermitteln und anschließend mit `tage_bis()` die verbleibenden Tage auszurechnen.

### 2.3 Bestätigung für Schreibaktionen

In `agent.py` wurde TODO 3b umgesetzt. Schreibende Werkzeuge wie `raum_buchen` werden nur ausgeführt, wenn die Person die Aktion im Terminal mit `j` bestätigt.

**Test 1 – Buchung ablehnen**

Frage: Buche mir O-108 am Freitag um 9:45 Uhr für die Lerngruppe Kim.

**Trajektorie:**

1. Der Agent ruft `raum_buchen(datum="2026-11-05", uhrzeit="09:45", name="Kim", raum="O-108")` auf.
2. Das Programm fragt nach einer Bestätigung.
3. Ich lehne mit `n` ab.
4. Das Werkzeug wird nicht ausgeführt und gibt die Fehlermeldung `Die Buchung wurde vom Benutzer abgelehnt` zurück.
5. Das Modell informiert mich darüber, dass die Buchung abgelehnt wurde.

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 1 |
| Modellaufrufe | 2 |
| Eingabe-Tokens | 1292 |
| Dauer | 121,7 Sekunden |
| Buchung ausgeführt? | Nein |

**Auswertung:**

Die Bestätigung funktioniert. Nach der Ablehnung hat der Agent keinen weiteren Buchungsversuch unternommen.

Allerdings hat er den 05.11.2026 statt des gewünschten 06.11.2026 ausgewählt. Dies zeigt, warum eine Bestätigung wichtig ist, bei der alle Buchungsargumente angezeigt werden.

#### Test 2 – Buchung bestätigen

**Frage:** Buche Raum O-108 am 06.11.2026 um 09:45 Uhr für die Lerngruppe Kim.

**Trajektorie:**

1. Der Agent ruft `raum_buchen(datum="2026-11-06", uhrzeit="09:45", name="Kim", raum="O-108")` auf.
2. Das Programm fragt nach einer Bestätigung.
3. Ich bestätige die Buchung mit `j`.
4. Der MCP-Server meldet: `Buchung erfolgreich: O-108 am 2026-11-06 um 09:45 für Kim.`
5. Das Sprachmodell antwortet trotzdem mit `Dazu habe ich keine Information.`

**Messergebnisse:**

| Kennzahl | Ergebnis |
|---|---|
| Werkzeugaufrufe | 1 |
| Modellaufrufe | 2 |
| Eingabe-Tokens | 1311 |
| Dauer | 70,3 Sekunden |
| Buchung erfolgreich? | Ja |
| Modellantwort korrekt? | Nein |

**Auswertung:**

Die Bestätigungsfunktion funktioniert sowohl bei einer Ablehnung als auch bei einer Zustimmung. Nach der Bestätigung wurde die Buchung im MCP-Server erfolgreich gespeichert.

Allerdings hat das Sprachmodell die erfolgreiche Buchung nicht richtig wiedergegeben. Es antwortete, dass es keine Informationen habe, obwohl das Werkzeug die Buchung bestätigt hatte. Dies zeigt, dass eine korrekte Werkzeugausführung nicht automatisch zu einer korrekten Modellantwort führt.

#### Aufgabe 2 – Erkennung schreibender Werkzeuge

In `mcp_werkzeuge.py` werden schreibende Werkzeuge anhand ihres Namens erkannt. Dafür wird überprüft, ob der Werkzeugname mit bestimmten Begriffen wie `raum_buchen`, `buche`, `loesche` oder `sende` beginnt.

Das ist nicht besonders zuverlässig, weil ein schreibendes Werkzeug auch anders heißen könnte und dann keine Bestätigung verlangen würde.

Besser wäre es, wenn der MCP-Server diese Information über Tool Annotations bereitstellt. Damit könnte der Client erkennen, ob ein Werkzeug nur Daten liest oder auch verändert. Für sicherheitskritische Aktionen sollte zusätzlich eine eigene Prüfung erfolgen.


## Teil 3 – Verbessern und messen

### 3.1 Verbesserung des System-Prompts

Ich habe eine neue Prompt-Version `agent.v2.yaml` erstellt. Die ursprüngliche Version `agent.v1.yaml` wurde nicht verändert.

In Version 2 habe ich zusätzliche Regeln zur Werkzeugauswahl, Datumsberechnung, Wissenssuche und Fehlerbehandlung ergänzt. Außerdem wurden zwei Beispielabläufe für eine Mensafrage und die Prüfungsanmeldung hinzugefügt.

**Messbefehl:**

```bash
docker compose run --rm app messen.py prompts/agent.v1.yaml prompts/agent.v2.yaml
```

**Ergebnisse mit llama3.2:3b (13 Aufgaben):**

| Variante | Antwort | Werkz. | ungültig | Fehler | Abbruch | Aufrufe Ø | Modell Ø | Tokens Ø | Dauer Ø |
|---|---|---|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 1/13 | 9/13 | 0 | 5 | 0 | 0,9 | 1,9 | 1269 | 12,1 s |
| agent.v2.yaml | 1/13 | 9/13 | 0 | 5 | 0 | 0,9 | 1,9 | 2338 | 15,7 s |

**Richtige Antworten nach Aufgabentyp:**

| Variante | datum | direkt | wissen | mehrschritt | schreibend | ohne | fehlt |
|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 0/4 | 1/1 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 |
| agent.v2.yaml | 0/4 | 1/1 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 |

**Auswertung:**

Der neue Prompt hat in dieser Messung keine Verbesserung gebracht. Beide Versionen konnten nur eine von 13 Aufgaben richtig beantworten.

Version 2 benötigt deutlich mehr Eingabe-Tokens und ist langsamer. Bei Datumsfragen und der Werkzeugauswahl macht das Modell weiterhin Fehler.

Ein ausführlicherer Prompt allein reicht bei `llama3.2:3b` offenbar nicht aus, um zuverlässige Ergebnisse zu erzielen. Deshalb probiere ich als zweite Verbesserung fehlertolerantere Werkzeuge aus.

### 3.2 Verbesserung der MCP-Werkzeuge (Poka-Yoke)

Als zweite Verbesserung habe ich die MCP-Werkzeuge `raum_frei`, `raum_buchen` und `mensa_speiseplan` fehlertoleranter gemacht.

Dafür wurde die Funktion `_datum_normalisieren()` ergänzt. Sie wandelt relative Datumsangaben wie `heute`, `morgen` und Wochentage in ein konkretes Datum um. Eine angehängte Uhrzeit wird ignoriert.

Dadurch führen solche Eingaben nicht mehr automatisch zu einem Werkzeugfehler.

**Messbefehl:**

```bash
docker compose run --rm app messen.py prompts/agent.v1.yaml
```

**Messergebnisse nach Poka-Yoke (llama3.2:3b):**

| Variante | Antwort | Werkz. | ungültig | Fehler | Abbruch | Aufrufe Ø | Modell Ø | Tokens Ø | Dauer Ø |
|---|---|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 4/13 | 10/13 | 0 | 0 | 0 | 0,8 | 1,8 | 1293 | 11,8 s |

**Richtige Antworten nach Aufgabentyp:**

| Variante | datum | direkt | wissen | mehrschritt | schreibend | ohne | fehlt |
|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 2/4 | 1/1 | 1/4 | 0/1 | 0/1 | 0/1 | 0/1 |

**Vergleich mit der vorherigen Messung:**

Vor Poka-Yoke wurden 1 von 13 Aufgaben richtig beantwortet und fünf Werkzeugfehler registriert. Nach der Verbesserung waren es 4 von 13 richtigen Antworten und keine Werkzeugfehler mehr.

Die fehlertoleranteren Werkzeuge haben insbesondere die Datumsverarbeitung verbessert. Allerdings interpretiert das Sprachmodell die erhaltenen Ergebnisse teilweise weiterhin falsch.

Beispielsweise meldete `raum_buchen` eine erfolgreiche Buchung, aber der Agent antwortete trotzdem mit „Dazu habe ich keine Information“.

**Fazit:**

Die Werkzeugverbesserung war in diesem Messlauf erfolgreicher als die Prompt-Verbesserung. Poka-Yoke reduziert Fehler bei den Werkzeugargumenten, kann aber Fehler bei der Interpretation der Ergebnisse nicht vollständig verhindern.

### 3.3 Vergleich zwischen Agent und Workflow

Nach der Verbesserung der MCP-Werkzeuge habe ich die beiden Agent-Prompts und den festen Routing-Workflow miteinander verglichen.

**Messbefehl:**

```bash
docker compose run --rm app messen.py prompts/agent.v1.yaml prompts/agent.v2.yaml workflow
```

**Messergebnisse mit llama3.2:3b:**

| Variante | Antwort | Werkz. | ungültig | Fehler | Abbruch | Aufrufe Ø | Modell Ø | Tokens Ø | Dauer Ø |
|---|---|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 4/13 | 10/13 | 0 | 0 | 0 | 0,8 | 1,8 | 1293 | 12,8 s |
| agent.v2.yaml | 4/13 | 9/13 | 0 | 4 | 0 | 0,9 | 1,9 | 2377 | 21,0 s |
| workflow | 5/13 | 8/13 | 0 | 3 | 0 | 0,8 | 2,0 | 461 | 7,1 s |

**Richtige Antworten nach Aufgabentyp:**

| Variante | datum | direkt | wissen | mehrschritt | schreibend | ohne | fehlt |
|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 2/4 | 1/1 | 1/4 | 0/1 | 0/1 | 0/1 | 0/1 |
| agent.v2.yaml | 1/4 | 1/1 | 0/4 | 0/1 | 1/1 | 0/1 | 1/1 |
| workflow | 2/4 | 0/1 | 1/4 | 0/1 | 0/1 | 1/1 | 1/1 |

**Auswertung:**

Der Workflow hat mit 5 von 13 richtigen Antworten etwas besser abgeschnitten als beide Agent-Versionen mit jeweils 4 von 13.

Besonders bei Aufgaben ohne benötigtes Werkzeug oder mit fehlenden Informationen war der Workflow besser. Bei direkten Fragen waren dagegen beide Agenten erfolgreich.

Der Unterschied liegt darin, dass der Workflow feste Abläufe verwendet, während der Agent selbstständig entscheidet, welche Werkzeuge er benötigt. Dadurch ist der Agent flexibler, kann aber auch falsche Entscheidungen treffen.

Der Workflow war mit durchschnittlich 461 Eingabe-Tokens und 7,1 Sekunden deutlich sparsamer und schneller. Agent v2 benötigte dagegen 2377 Tokens und 21,0 Sekunden pro Aufgabe.

Trotz der Verbesserungen konnten alle Varianten die mehrschrittige Aufgabe nicht korrekt lösen. Außerdem macht das Sprachmodell weiterhin Fehler bei der Interpretation von Werkzeugergebnissen.

**Zwischenfazit:**

Für einfache, vorhersehbare Aufgaben erscheint der Workflow sinnvoller. Für Aufgaben, bei denen die benötigten Schritte vorher nicht feststehen, bietet ein Agent mehr Flexibilität. Die bisherige Messung zeigt aber, dass `llama3.2:3b` nicht besonders zuverlässig arbeitet.

### 3.4 Vergleich mit qwen2.5:3b und Beantwortung der Aufgaben

Zusätzlich zu `llama3.2:3b` wurden alle drei Varianten mit `qwen2.5:3b` getestet.

**Messbefehl:**

```bash
docker compose run --rm -e LLM_MODEL=qwen2.5:3b app messen.py prompts/agent.v1.yaml prompts/agent.v2.yaml workflow
```

**Messergebnisse mit qwen2.5:3b:**

| Variante | Antwort | Werkz. | ungültig | Fehler | Abbruch | Aufrufe Ø | Modell Ø | Tokens Ø | Dauer Ø |
|---|---|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 5/13 | 8/13 | 0 | 1 | 0 | 0,6 | 1,6 | 1741 | 6,2 s |
| agent.v2.yaml | 7/13 | 8/13 | 0 | 0 | 0 | 0,5 | 1,5 | 2513 | 6,3 s |
| workflow | 2/13 | 7/13 | 0 | 2 | 0 | 0,8 | 2,0 | 429 | 4,8 s |

**Richtige Antworten nach Aufgabentyp:**

| Variante | datum | direkt | wissen | mehrschritt | schreibend | ohne | fehlt |
|---|---|---|---|---|---|---|---|
| agent.v1.yaml | 2/4 | 1/1 | 0/4 | 0/1 | 1/1 | 0/1 | 1/1 |
| agent.v2.yaml | 4/4 | 1/1 | 0/4 | 0/1 | 1/1 | 0/1 | 1/1 |
| workflow | 1/4 | 0/1 | 0/4 | 0/1 | 0/1 | 0/1 | 1/1 |

#### Aufgabe 1 – Welcher Hebel hat am meisten gebracht?

Die Prompt-Verbesserung brachte bei Qwen den größten Vorteil bei Datumsfragen. Mit `agent.v1.yaml` wurden 2 von 4 Datumsaufgaben gelöst, mit `agent.v2.yaml` alle 4. Bei Llama brachte der längere Prompt dagegen keine höhere Gesamtzahl richtiger Antworten.

Durch Poka-Yoke konnten die Werkzeuge relative Datumsangaben wie `heute`, `morgen` und `Freitag` direkt verarbeiten. Bei Llama v1 verbesserte sich die Trefferzahl im Vergleichslauf von 1/13 auf 4/13, während die Werkzeugfehler von fünf auf null zurückgingen. Wegen möglicher Schwankungen lässt sich die Verbesserung nicht vollständig isoliert auf Poka-Yoke zurückführen.

#### Aufgabe 2 – Wann gewinnt der Workflow, wann der Agent?

Bei Llama erreichte der Workflow 5/13 richtige Antworten und war damit knapp besser als beide Agenten mit jeweils 4/13. Besonders bei Aufgaben ohne notwendiges Werkzeug oder mit fehlenden Informationen schnitt er besser ab.

Bei Qwen war dagegen `agent.v2.yaml` mit 7/13 deutlich erfolgreicher als der Workflow mit 2/13. Der Agent war besonders bei Datumsfragen, direkten Fragen und der Buchungsaufgabe überlegen.

Der Workflow verwendet feste Abläufe und ist dadurch schneller und sparsamer, kann aber nicht flexibel auf jede Situation reagieren. Der Agent kann selbst Werkzeuge auswählen und weitere Schritte durchführen, trifft dabei allerdings manchmal falsche Entscheidungen.

#### Aufgabe 3 – Welches Modell würden wir wählen?

Für den Agenten würde ich `qwen2.5:3b` mit `agent.v2.yaml` verwenden. Diese Kombination erreichte mit 7/13 richtigen Antworten das beste Ergebnis aller getesteten Varianten und benötigte durchschnittlich 6,3 Sekunden pro Aufgabe.

Für den Workflow würde ich `llama3.2:3b` wählen. Damit erreichte der Workflow 5/13 richtige Antworten, während Qwen nur 2/13 schaffte. Der Llama-Workflow benötigte durchschnittlich 461 Eingabe-Tokens und 7,1 Sekunden.

Insgesamt bleibt die Zuverlässigkeit beider Modelle begrenzt. Besonders bei Wissensfragen und mehrschrittigen Aufgaben müssen die Ergebnisse weiterhin kritisch überprüft werden.

#### Aufgabe 4 – Großes Modell aus der Academic Cloud

Dieser Zusatzvergleich wurde bisher nicht durchgeführt. Er setzt einen Zugang zur Academic Cloud voraus.