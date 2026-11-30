"""Campus-Werkzeuge als MCP-Server.

Dieser Server läuft als eigener Container und bietet seine Werkzeuge über
das Model Context Protocol (MCP) an. Jeder MCP-Client kann sie nutzen:
unser Agent, aber genauso Claude Desktop, Cursor oder der MCP Inspector.

Transport: Streamable HTTP unter http://<host>:8000/mcp

Die Daten sind ausgedacht und liegen in belegung.json und speiseplan.json.
Buchungen landen nur im Arbeitsspeicher und sind nach einem Neustart weg.
"""

import json
from datetime import date, timedelta
from pathlib import Path
import os

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import PlainTextResponse

HIER = Path(__file__).parent
BELEGUNG = json.loads((HIER / "belegung.json").read_text(encoding="utf-8"))
SPEISEPLAN = json.loads((HIER / "speiseplan.json").read_text(encoding="utf-8"))

# Zeitfenster, in denen Seminarräume belegt oder gebucht werden können
SLOTS = ["08:00", "09:45", "11:30", "14:00", "15:45", "17:30"]
WOCHENTAGE = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]

# Buchungen von Studierenden: {(raum, datum, slot): name}
buchungen: dict[tuple[str, str, str], str] = {}

mcp = FastMCP("campus", host="0.0.0.0", port=8000)


def _wochentag(datum: str) -> str:
    return WOCHENTAGE[date.fromisoformat(datum).weekday()]


def _belegt(raum: str, datum: str) -> dict[str, str]:
    """Alle belegten Slots eines Raums an einem Datum, mit Grund."""
    plan = BELEGUNG["raeume"].get(raum, {})
    belegt = dict(plan.get(_wochentag(datum), {}))
    for (r, d, slot), name in buchungen.items():
        if r == raum and d == datum:
            belegt[slot] = f"gebucht von {name}"
    return belegt


@mcp.tool()
def raeume_auflisten() -> str:
    """Listet alle Seminarräume, die Studierende zum Lernen buchen können,
    mit Gebäude und Zahl der Plätze."""
    zeilen = [f"{r}: {info['plaetze']} Plätze, {info['ausstattung']}"
              for r, info in BELEGUNG["raeume"].items()]
    return "\n".join(zeilen)


@mcp.tool()
def raum_frei(raum: str, datum: str) -> str:
    """Zeigt, in welchen Zeitfenstern ein Seminarraum an einem Tag frei ist.

    raum: Raumnummer wie O-108 (Gebäude, Bindestrich, Nummer)
    datum: JJJJ-MM-TT, heute, morgen oder Wochentag.
           Angehängte Uhrzeiten werden ignoriert.
    """
    raum = raum.strip().upper()
    if raum not in BELEGUNG["raeume"]:
        return f"Fehler: Raum {raum} gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten."
    try:
        datum = normalisiere_datum(datum);
    except (ValueError, IndexError):
        return "Fehler: Ungültige Datumseingabe."
    
    try:
        tag = _wochentag(datum)
    except ValueError:
        return f"Fehler: '{datum}' ist kein Datum im Format JJJJ-MM-TT."
    if tag in ("samstag", "sonntag"):
        return f"{raum} ist am {tag} geschlossen."
    belegt = _belegt(raum, datum)
    frei = [s for s in SLOTS if s not in belegt]
    return (f"{raum} am {datum} ({tag}): frei um {', '.join(frei) or 'keinem Slot'}. "
            f"Belegt: {', '.join(f'{s} ({g})' for s, g in sorted(belegt.items())) or 'nichts'}.")


# TODO 3a: Werkzeug raum_buchen
#
# Schreibt ein Werkzeug raum_buchen(raum, datum, uhrzeit, name), das einen
# freien Slot für eine Person bucht und in `buchungen` einträgt.
#  - uhrzeit muss einer der SLOTS sein, sonst Fehlermeldung mit den gültigen Slots.
#  - Ist der Slot belegt, gebt eine Fehlermeldung zurück, die sagt, was frei ist.
#  - Sonst eintragen und eine Bestätigung zurückgeben.
# Fehler gebt ihr als Text zurück, der mit "Fehler:" beginnt, statt eine
# Exception zu werfen. Das Modell liest den Text und kann sich korrigieren.
# Der Docstring ist die Beschreibung, die das Modell sieht. Schreibt ihn sorgfältig.
@mcp.tool()
def raum_buchen(raum: str, datum: str, uhrzeit: str, name: str) -> str:
    """Bucht einen freien Seminarraum für eine Person.

    raum: Raumnummer, z. B. O-108.
    datum: JJJJ-MM-TT, heute, morgen oder Wochentag.
           Angehängte Uhrzeiten werden ignoriert.
    uhrzeit: Erlaubter Zeitslot, z. B. 09:45.
    name: Name der buchenden Person.
    """
#  - Prüft wie raum_frei, ob Raum und Datum gültig sind.
    raum = raum.strip().upper()
    if raum not in BELEGUNG["raeume"]:
        return f"Fehler: Raum {raum} gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten."
    
    try: 
        datum = normalisiere_datum(datum);
    except (ValueError, IndexError):
            return "Fehler: Ungültige Datumseingabe."
    try:
        tag = _wochentag(datum)
    except ValueError:
        return f"Fehler: '{datum}' ist kein Datum im Format JJJJ-MM-TT."
    if tag in ("samstag", "sonntag"):
            return f"{raum} ist am {tag} geschlossen."
#   - uhrzeit muss einer der SLOTS sein, sonst Fehlermeldung mit den gültigen Slots.
    if uhrzeit not in SLOTS:
        return f"Fehler: '{uhrzeit}' nicht in {SLOTS}"
    #if slot taken -> errorSolutionMessage
    belegt = _belegt(raum, datum)
    if uhrzeit in belegt:
        frei = [slot for slot in SLOTS if slot not in belegt]
        return f"Fehler: {uhrzeit} ist bereits belegt. Frei sind: {', '.join(frei)}"
    #else enter booking and return confirmation
    # Buchungen von Studierenden: {(raum, datum, slot): name}
    buchungen[(raum, datum, uhrzeit)] = name
    return f"Raum : {raum} ist am {datum} um {uhrzeit} für {name} gebucht"



@mcp.tool()
def mensa_speiseplan(datum: str) -> str:
    """Speiseplan der Mensa (Gebäude M) für einen Tag, mit Preisen für Studierende.

  
    datum: JJJJ-MM-TT, heute, morgen oder Wochentag.
           Angehängte Uhrzeiten werden ignoriert.
    """

    try:
        datum = normalisiere_datum(datum)
    except (ValueError, IndexError):
        return "Fehler: Ungültige Datumsangabe."
    
    try:
        tag = _wochentag(datum)
    except ValueError:
        return f"Fehler: '{datum}' ist kein Datum im Format JJJJ-MM-TT."
    gerichte = SPEISEPLAN.get(tag)
    if not gerichte:
        return f"Am {tag} ({datum}) hat die Mensa geschlossen."
    return f"Mensa am {tag}, {datum}:\n" + "\n".join(f"- {g}" for g in gerichte)


@mcp.custom_route("/zuruecksetzen", methods=["POST"])
async def zuruecksetzen(request: Request) -> PlainTextResponse:
    """Kein Werkzeug, nur für messen.py: alle Buchungen löschen,
    damit jede Messung mit derselben Raumbelegung startet."""
    buchungen.clear()
    return PlainTextResponse("ok")

#Hilfsfunktion
def normalisiere_datum(datum: str) -> str:
    heute = date.fromisoformat(
        os.getenv("HEUTE") or date.today().isoformat()
    )

    datum = datum.strip().lower()

    # Angehängte Uhrzeit entfernen
    datum = datum.split("t")[0] if len(datum) > 10 and datum[10] == "t" else datum
    datum = datum.split()[0]

    if datum == "heute":
        return heute.isoformat()

    if datum == "morgen":
        return (heute + timedelta(days=1)).isoformat()

    wochentage = [
        "montag", "dienstag", "mittwoch",
        "donnerstag", "freitag", "samstag", "sonntag"
    ]

    if datum in wochentage:
        ziel = wochentage.index(datum)
        differenz = (ziel - heute.weekday()) % 7
        return (heute + timedelta(days=differenz)).isoformat()

    return date.fromisoformat(datum).isoformat()


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
