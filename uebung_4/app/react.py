
"""ReAct-Agent ohne natives Function Calling.

Das Modell schreibt Werkzeugaufrufe als Text:
    Thought: ...
    Action: heute({})

Das Programm erkennt die Action mit einem regulären Ausdruck,
führt das Werkzeug aus und liefert eine Observation zurück.

Aufruf:
    docker compose run --rm app react.py "Was gibt es heute in der Mensa?"
"""

import argparse
import re
import time
from types import SimpleNamespace

from agent import (
    MAX_SCHRITTE,
    STANDARD_PROMPT,
    Ergebnis,
    Schritt,
    alle_werkzeuge,
    fragen,
    werkzeug_ausfuehren,
    zeige_schritt,
)
from llm import MODEL, client
from prompts import Prompt, lade
from werkzeuge import Werkzeug


# Erkennt beispielsweise: Action: heute({})
ACTION_REGEX = re.compile(
    r"^\s*Action:\s*([a-zA-Z_]\w*)\s*\(\s*(\{[^\r\n]*\})\s*\)\s*$",
    re.MULTILINE,
)

FINAL_REGEX = re.compile(
    r"^\s*Final Answer:\s*(.*)",
    re.MULTILINE | re.DOTALL,
)


def werkzeug_beschreibungen(werkzeuge: list[Werkzeug]) -> str:
    """Erstellt Textbeschreibungen aus den Werkzeugdefinitionen."""
    beschreibungen = []

    for werkzeug in werkzeuge:
        definition = werkzeug.als_tool()["function"]
        beschreibungen.append(
            f"Name: {definition['name']}\n"
            f"Beschreibung: {definition.get('description', '')}\n"
            f"Parameter (JSON-Schema): {definition.get('parameters', {})}"
        )

    return "\n\n".join(beschreibungen)


def react(
    aufgabe: str,
    werkzeuge: list[Werkzeug],
    prompt: Prompt,
    max_schritte: int = MAX_SCHRITTE,
    bestaetigen=fragen,
    zeigen: bool = False,
) -> Ergebnis:
    """Führt eine ReAct-Schleife ohne natives Function Calling aus."""

    verzeichnis = {w.name: w for w in werkzeuge}

    anweisung = f"""Du bist ein Campus-Assistent.

Du darfst Werkzeuge ausschließlich durch Text im folgenden Format aufrufen.

Verfügbare Werkzeuge:
{werkzeug_beschreibungen(werkzeuge)}

Antworte bei einem Werkzeugaufruf genau so:

Thought: Ich muss eine Information ermitteln.
Action: werkzeugname({{"parameter": "wert"}})

Beispiel:
Thought: Ich muss zuerst das heutige Datum ermitteln.
Action: heute({{}})

Wenn du fertig bist, antworte ausschließlich so:

Final Answer: Deine Antwort an die Person.

Regeln:
- Verwende nur die aufgelisteten Werkzeuge.
- Verwende gültiges JSON mit doppelten Anführungszeichen.
- Schreibe genau eine Action pro Modellantwort.
- Schreibe Action und Argumente in eine einzige Zeile.
- Erfinde keine Werkzeugergebnisse.
- Warte nach einer Action auf die Observation.
- Nach einer Observation darfst du eine weitere Action ausführen.
- Wenn kein Werkzeug benötigt wird, gib direkt Final Answer aus.
"""

    nachrichten = prompt.nachrichten(aufgabe)

    # ReAct-Regeln vor der Benutzerfrage in den Kontext einfügen.
    nachrichten.insert(
        len(nachrichten) - 1,
        {"role": "system", "content": anweisung},
    )

    ergebnis = Ergebnis(antwort="")
    start = time.perf_counter()

    for _ in range(max_schritte):

        # 1. Modell ohne natives Function Calling aufrufen
        antwort = client.chat.completions.create(
            model=MODEL,
            messages=nachrichten,
            temperature=prompt.temperature,
            max_tokens=500,
        )

        ergebnis.modellaufrufe += 1

        if antwort.usage:
            ergebnis.eingabe_tokens += antwort.usage.prompt_tokens
            ergebnis.ausgabe_tokens += antwort.usage.completion_tokens

        text = antwort.choices[0].message.content or ""

        # 2. Finale Antwort erkennen
        final = FINAL_REGEX.search(text)

        if final:
            ergebnis.antwort = final.group(1).strip()
            ergebnis.sekunden = time.perf_counter() - start
            return ergebnis

        # 3. Werkzeugaufruf über Regex erkennen
        match = ACTION_REGEX.search(text)

        nachrichten.append({
            "role": "assistant",
            "content": text,
        })

        if not match:
            # Falsches Textformat: Modell zur Korrektur auffordern
            nachrichten.append({
                "role": "user",
                "content": (
                    "Observation: Fehler: Kein gültiger Werkzeugaufruf "
                    "erkannt. Verwende genau das Format "
                    'Action: werkzeug({"parameter": "wert"}) '
                    "oder Final Answer: ..."
                ),
            })
            continue

        name = match.group(1)
        argumente_json = match.group(2)

        # 4. Textaufruf in das erwartete Format umwandeln
        aufruf = SimpleNamespace(
            function=SimpleNamespace(
                name=name,
                arguments=argumente_json,
            )
        )

        # 5. Vorhandene Werkzeugausführung wiederverwenden
        schritt = werkzeug_ausfuehren(
            aufruf,
            verzeichnis,
            bestaetigen,
        )

        ergebnis.schritte.append(schritt)

        if zeigen:
            zeige_schritt(schritt)

        # 6. Werkzeugergebnis als Observation zurückgeben
        nachrichten.append({
            "role": "user",
            "content": f"Observation: {schritt.ergebnis}",
        })

    # Schrittlimit erreicht
    ergebnis.antwort = (
        f"Abgebrochen nach {max_schritte} Modellaufrufen ohne Antwort."
    )
    ergebnis.abgebrochen = True
    ergebnis.sekunden = time.perf_counter() - start

    return ergebnis


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Campus-Agent mit textbasiertem ReAct"
    )

    parser.add_argument(
        "aufgabe",
        nargs="?",
        default="Was gibt es heute in der Mensa?",
    )
    parser.add_argument("--prompt", default=STANDARD_PROMPT)
    parser.add_argument("--ohne-mcp", action="store_true")
    parser.add_argument("--max-schritte", type=int, default=MAX_SCHRITTE)

    args = parser.parse_args()

    werkzeuge = alle_werkzeuge(not args.ohne_mcp)

    print(f"Modell: {MODEL}")
    print(f"Werkzeuge: {', '.join(w.name for w in werkzeuge)}\n")

    ergebnis = react(
        args.aufgabe,
        werkzeuge,
        lade(args.prompt),
        max_schritte=args.max_schritte,
        zeigen=True,
    )

    print(f"\n{ergebnis.antwort}\n")
    print(
        f"  {len(ergebnis.schritte)} Werkzeugaufrufe · "
        f"{ergebnis.modellaufrufe} Modellaufrufe · "
        f"{ergebnis.eingabe_tokens} Eingabe-Tokens · "
        f"{ergebnis.sekunden:.1f} s · {MODEL}"
    )
