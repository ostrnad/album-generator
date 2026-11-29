#!/usr/bin/env python3
"""Testseite für <album-stationen> erzeugen (ARCHITEKTUR.md 7.1, STATIONEN.md 15).

Aufruf:  python widgets/stationen/testseite.py <ausgabeordner>

Liest die Testfälle aus testdaten/faelle.toml, bereitet sie mit fotoalbum.stationen_daten auf wie der Bau des
Albums und schreibt die Testseite samt Fallseiten nach <ausgabeordner>.
"""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "gemeinsam"))
import testseite as ts  # noqa: E402

fa = ts.fa
KOMPONENTEN = ["abschnitt", "stationen"]


def faelle_lesen() -> list[dict]:
    with open(HIER / "testdaten" / "faelle.toml", "rb") as f:
        return tomllib.load(f)["fall"]


def daten(fall: dict) -> dict:
    """Ausschnitt für den JSON-Block; bei json = true ungeprüft wie von einer fremden Seite."""
    if fall.get("json"):
        return {"version": 1, "eintraege": fall["station"]}
    return fa.stationen_daten({"station": fall["station"]})


def faelle() -> list[dict]:
    ergebnis = []
    for f in faelle_lesen():
        inhalt = '<album-stationen data-daten="stationen"></album-stationen>'
        if f.get("abschnitt"):
            inhalt = f'<album-abschnitt titel="Stationen">{inhalt}</album-abschnitt>'
        inhalt = f'<div style="grid-column:1/-1">{inhalt}</div>'
        ergebnis.append({"name": f["name"], "beschreibung": f["beschreibung"], "inhalt": inhalt,
                         "widget_daten": {"stationen": daten(f)}, "bloecke": []})
    return ergebnis


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    index = ts.schreiben(
        ausgabe, "Testseite: Stationen",
        "Stationen als Zeitleiste. Ohne JavaScript ist nichts zu sehen (G2′).",
        faelle(), KOMPONENTEN)
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
