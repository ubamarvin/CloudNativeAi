"""Campus-Werkzeuge als MCP-Server.

Dieser Server läuft als eigener Container und bietet seine Werkzeuge über
das Model Context Protocol (MCP) an. Jeder MCP-Client kann sie nutzen:
unser Agent, aber genauso Claude Desktop, Cursor oder der MCP Inspector.

Transport: Streamable HTTP unter http://<host>:8000/mcp

Die Daten sind ausgedacht und liegen in belegung.json und speiseplan.json.
Buchungen liegen bei konfiguriertem Valkey im gemeinsamen Speicher,
ansonsten im lokalen Arbeitsspeicher.
"""

import json
import os
import re
import redis
from datetime import date, timedelta
from pathlib import Path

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

redis_url = os.environ.get("REDIS_URL")
speicher = redis.Redis.from_url(redis_url, decode_responses=True) if redis_url else None

mcp = FastMCP("campus", host="0.0.0.0", port=8000, stateless_http=True)


def _wochentag(datum: str) -> str:
    return WOCHENTAGE[date.fromisoformat(datum).weekday()]


def _datum_normalisieren(datum: str) -> str:
    """Wandelt heute, morgen und Wochentage in JJJJ-MM-TT um."""

    datum = datum.strip().lower()

    # Angehaengte Uhrzeit entfernen, z. B. "Freitag 09:45"
    datum = re.sub(r"\s+\d{1,2}:\d{2}$", "", datum)

    # Festgelegtes Testdatum oder echtes Datum verwenden
    heute = (
        date.fromisoformat(os.environ["HEUTE"])
        if os.environ.get("HEUTE")
        else date.today()
    )

    if datum == "heute":
        return heute.isoformat()

    if datum == "morgen":
        return (heute + timedelta(days=1)).isoformat()

    if datum in WOCHENTAGE:
        ziel_tag = WOCHENTAGE.index(datum)
        differenz = (ziel_tag - heute.weekday()) % 7
        return (heute + timedelta(days=differenz)).isoformat()

    # Bereits konkretes Datum pruefen
    ziel = date.fromisoformat(datum)

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", datum):
        raise ValueError("Ungueltiges Datumsformat")

    return ziel.isoformat()



def _belegt(raum: str, datum: str) -> dict[str, str]:
    """Alle belegten Slots eines Raums an einem Datum, mit Grund."""
    plan = BELEGUNG["raeume"].get(raum, {})
    belegt = dict(plan.get(_wochentag(datum), {}))
    if speicher is not None:
        for key in speicher.scan_iter(f"buchung:{raum}:{datum}:*"):
            name = speicher.get(key)
            if name is not None:
                belegt[key.removeprefix(f"buchung:{raum}:{datum}:")] = f"gebucht von {name}"
    else:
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
    """Zeigt, in welchen Zeitfenstern ein Seminarraum frei ist.

    raum: Raumnummer wie O-108
    datum: JJJJ-MM-TT, heute, morgen oder Wochentag wie Freitag.
           Eine angehängte Uhrzeit wird ignoriert.
    """
    raum = raum.strip().upper()

    if raum not in BELEGUNG["raeume"]:
        return f"Fehler: Raum {raum} gibt es nicht oder er ist nicht buchbar. Nutze raeume_auflisten."

    try:
        datum = _datum_normalisieren(datum)
        tag = _wochentag(datum)
    except ValueError:
        return f"Fehler: '{datum}' ist keine gültige Datumsangabe."

    if tag in ("samstag", "sonntag"):
        return f"{raum} ist am {tag} geschlossen."

    belegt = _belegt(raum, datum)
    frei = [s for s in SLOTS if s not in belegt]

    return (
        f"{raum} am {datum} ({tag}): "
        f"frei um {', '.join(frei) or 'keinem Slot'}. "
        f"Belegt: {', '.join(f'{s} ({g})' for s, g in sorted(belegt.items())) or 'nichts'}."
    )



@mcp.tool()
def raum_buchen(raum: str, datum: str, uhrzeit: str, name: str) -> str:
    """Bucht einen freien Seminarraum für eine Person oder Lerngruppe.

    raum: Raumnummer wie O-108
    datum: Datum als JJJJ-MM-TT, "heute", "morgen" oder Wochentag
       wie "Freitag". Eine angehängte Uhrzeit wird ignoriert.
    uhrzeit: Beginn des Zeitfensters, zum Beispiel 09:45
    name: Name der Person oder Lerngruppe, für die gebucht wird

    Prüft die Verfügbarkeit und speichert die Buchung.
    Eine erneute Buchung für denselben Namen bestätigt die bestehende Buchung.
    """

    # Raum überprüfen
    raum = raum.strip().upper()
    if raum not in BELEGUNG["raeume"]:
        return f"Fehler: Raum {raum} gibt es nicht oder er ist nicht buchbar."

    # Datum überprüfen
    try:
        datum = _datum_normalisieren(datum)
        tag = _wochentag(datum)
    except ValueError:
        return f"Fehler: '{datum}' ist keine gültige Datumsangabe."

    # Wochenende überprüfen
    if tag in ("samstag", "sonntag"):
        return f"Fehler: {raum} ist am {tag} geschlossen."

    # Uhrzeit überprüfen
    if uhrzeit not in SLOTS:
        return (
            f"Fehler: Ungültige Uhrzeit {uhrzeit}. "
            f"Erlaubte Zeitfenster: {', '.join(SLOTS)}."
        )

    # Name überprüfen
    name = name.strip()
    if not name:
        return "Fehler: Ein Name für die Buchung muss angegeben werden."

    key = f"buchung:{raum}:{datum}:{uhrzeit}"
    vorhanden = speicher.get(key) if speicher is not None else buchungen.get((raum, datum, uhrzeit))
    if vorhanden == name:
        return f"Buchung erfolgreich: {raum} am {datum} um {uhrzeit} für {name}."

    # Bereits belegte Zeitfenster ermitteln
    belegt = _belegt(raum, datum)

    if uhrzeit in belegt:
        frei = [slot for slot in SLOTS if slot not in belegt]

        return (
            f"Fehler: {raum} ist am {datum} um {uhrzeit} bereits "
            f"belegt ({belegt[uhrzeit]}). "
            f"Freie Zeitfenster: {', '.join(frei) or 'keine'}."
        )

    # Buchung speichern
    if speicher is not None:
        if not speicher.set(key, name, nx=True):
            if speicher.get(key) == name:
                return f"Buchung erfolgreich: {raum} am {datum} um {uhrzeit} für {name}."
            return f"Fehler: {raum} ist am {datum} um {uhrzeit} bereits belegt."
    else:
        buchungen[(raum, datum, uhrzeit)] = name

    return (
        f"Buchung erfolgreich: {raum} am {datum} "
        f"um {uhrzeit} für {name}."
    )



@mcp.tool()
def mensa_speiseplan(datum: str) -> str:
    """Speiseplan der Mensa (Gebäude M) für einen Tag, mit Preisen für Studierende.

    datum: Datum als JJJJ-MM-TT, "heute", "morgen" oder Wochentag
       wie "Freitag". Eine angehängte Uhrzeit wird ignoriert.
    """
    try:
        datum = _datum_normalisieren(datum)
        tag = _wochentag(datum)
    except ValueError:
        return f"Fehler: '{datum}' ist keine gültige Datumsangabe."
    gerichte = SPEISEPLAN.get(tag)
    if not gerichte:
        return f"Am {tag} ({datum}) hat die Mensa geschlossen."
    return f"Mensa am {tag}, {datum}:\n" + "\n".join(f"- {g}" for g in gerichte)


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> PlainTextResponse:
    try:
        if speicher is not None:
            speicher.ping()
    except redis.RedisError:
        return PlainTextResponse("Speicher nicht erreichbar", status_code=503)
    return PlainTextResponse("ok")


@mcp.custom_route("/zuruecksetzen", methods=["POST"])
async def zuruecksetzen(request: Request) -> PlainTextResponse:
    """Kein Werkzeug, nur für messen.py: alle Buchungen löschen,
    damit jede Messung mit derselben Raumbelegung startet."""
    buchungen.clear()
    if speicher is not None:
        for key in speicher.scan_iter("buchung:*"):
            speicher.delete(key)
    return PlainTextResponse("ok")


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
