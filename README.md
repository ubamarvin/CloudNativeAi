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

