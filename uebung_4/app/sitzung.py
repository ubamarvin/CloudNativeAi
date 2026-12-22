"""Der Zustand einer Unterhaltung als Datenobjekt, mit Checkpoint auf der Platte.

In agent.py lebt der Zustand nur in lokalen Variablen der Funktion agent().
Ist die Funktion fertig oder stürzt das Programm ab, ist alles weg. Hier
machen wir den Zustand explizit: eine Sitzung enthält alles, was man braucht,
um später genau an derselben Stelle weiterzumachen.

  nachrichten     der vollständige Verlauf (System, User, Modell, Werkzeuge)
  schritte        alle Werkzeugaufrufe mit Ergebnis, für Ausgabe und Messung
  status          "laeuft", "wartet_auf_bestaetigung", "fertig" oder "abgebrochen"
  offene_aktion   der schreibende Werkzeugaufruf, der auf ein Ja oder Nein wartet

Ein Checkpoint ist die Sitzung als JSON-Datei unter sitzungen/<id>.json.
Frameworks wie LangGraph nennen das "Checkpointer". Mehr ist es nicht.
"""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from speicher import verbindung

ORDNER = Path("sitzungen")
MAX_NACHRICHTEN = 20  # Kurzzeit-Fenster: so viele Nachrichten sieht das Modell höchstens


@dataclass
class Sitzung:
    id: str
    nachrichten: list[dict] = field(default_factory=list)
    schritte: list[dict] = field(default_factory=list)
    status: str = "fertig"
    offene_aktion: dict | None = None
    antwort: str = ""
    modellaufrufe: int = 0
    eingabe_tokens: int = 0
    ausgabe_tokens: int = 0


def pfad(sitzungs_id: str) -> Path:
    # Path(...).name verhindert, dass eine ID wie ../../etc/x aus dem Ordner führt
    return ORDNER / f"{Path(sitzungs_id).name}.json"


def speichern(sitzung: Sitzung) -> Path:

    r = verbindung();
    if r is not None:
        r.set(f"sitzung:{sitzung.id}", json.dumps(asdict(sitzung), ensure_ascii=False))
        return pfad(sitzung.id)
    
    ORDNER.mkdir(parents=True, exist_ok=True)

    dateipfad = pfad(sitzung.id)

    daten = asdict(sitzung)

    temp_pfad = dateipfad.with_suffix(".tmp")
    temp_pfad.write_text(
        json.dumps(daten, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    temp_pfad.replace(dateipfad)

    return dateipfad



def laden(sitzungs_id: str) -> Sitzung | None:
    r = verbindung()
    if r is not None:
        daten = r.get(f"sitzung:{sitzungs_id}")
        return Sitzung(**json.loads(daten)) if daten is not None else None
    
    dateipfad = pfad(sitzungs_id)

    if not dateipfad.exists():
        return None

    daten = json.loads(
        dateipfad.read_text(encoding="utf-8")
    )

    return Sitzung(**daten)



def kuerzen(nachrichten: list[dict], max_nachrichten: int = MAX_NACHRICHTEN) -> list[dict]:
    """Kurzzeit-Memory als Fenster: System-Prompt plus die letzten Nachrichten.

    Der Checkpoint behält den ganzen Verlauf, nur das Modell sieht weniger.
    Das Fenster beginnt immer bei einer Nachricht der Person. Sonst stünde
    am Anfang ein Werkzeugergebnis, dessen Aufruf abgeschnitten wurde, und
    die API lehnt den Verlauf ab oder das Modell versteht ihn nicht.
    """
    system = [m for m in nachrichten if m["role"] == "system"]
    rest = [m for m in nachrichten if m["role"] != "system"]
    if len(rest) <= max_nachrichten:
        return system + rest
    start = len(rest) - max_nachrichten
    nach = [i for i in range(start, len(rest)) if rest[i]["role"] == "user"]
    vor = [i for i in range(start) if rest[i]["role"] == "user"]
    # Lieber zu viel als die aktuelle Frage abschneiden
    start = nach[0] if nach else (vor[-1] if vor else 0)
    return system + rest[start:]


if __name__ == "__main__":
    # Alle gespeicherten Sitzungen anzeigen:
    #   docker compose run --rm app sitzung.py
    for datei in sorted(ORDNER.glob("*.json")):
        s = laden(datei.stem)
        print(f"{s.id:<20} {s.status:<26} {len(s.nachrichten):>3} Nachrichten  {s.eingabe_tokens:>6} Tokens")
