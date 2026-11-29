#!/usr/bin/env python3
"""Testseite des Gesamtalbums: ein vollständiges Album mit allen Widgets aus synthetischen Daten.

Aufruf:  python widgets/album/testseite.py <ausgabeordner>

Kein Widget, sondern der „Gut-Fall“ des ganzen Albums ohne Grenzfälle: 13 Fotos, 2 Panoramen, 6 Stationen, Karte
mit Route und 3 Wanderungen (eine davon dreitägig). testdaten/erzeugen.py schreibt Fotos, GPX-Dateien und
album.toml; gebaut wird mit `fotoalbum.py build`. Die Kartenkacheln liefert der lokale Kachelserver der Wanderung,
es geht nichts ins Internet. Ausgabe: album.html (Hell/Dunkel nach System) und die Übersicht mit Handy-, Desktop-
und Ansicht ohne JavaScript.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
WIDGETS = HIER.parent
sys.path.insert(0, str(WIDGETS / "gemeinsam"))
import testseite as ts  # noqa: E402

fa = ts.fa


def _modul(name: str, pfad: Path):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


erzeugen = _modul("album_erzeugen", HIER / "testdaten" / "erzeugen.py")


def Kachelserver():
    """Der lokale Kachelserver der Wanderung (erfundene Landschaft)."""
    return _modul("wanderung_testseite", WIDGETS / "wanderung" / "testseite.py").Kachelserver()


def album_bauen(ordner: Path, kacheln: str) -> subprocess.CompletedProcess:
    """Testdaten nach ordner schreiben und das Album dort bauen (ordner/album.html); eigener HOME für den
    Kachel-Zwischenspeicher, damit die Testkacheln nicht beim Nutzer landen."""
    erzeugen.erzeugen(ordner, kacheln)
    return subprocess.run([sys.executable, str(fa.__file__), "build", str(ordner)], capture_output=True, text=True,
                          env={**os.environ, "HOME": str(ordner)})


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    ausgabe.mkdir(parents=True, exist_ok=True)
    with Kachelserver() as server, tempfile.TemporaryDirectory() as tmp:
        lauf = album_bauen(Path(tmp), server.vorlage)
        if lauf.returncode:
            sys.exit(lauf.stdout + lauf.stderr)
        shutil.copyfile(Path(tmp) / "album.html", ausgabe / "album.html")
    seite = (ausgabe / "album.html").read_text(encoding="utf-8")
    fall = {"name": "album",
            "beschreibung": "Eine Woche in den Bergen: Stationen, Karte, drei Wanderungen, Raster mit zwei Panoramen, "
                            "Großansicht",
            "seiten": {t: seite.replace('<html lang="de">', f'<html lang="de" data-theme="{t}">', 1)
                       for t in ("light", "dark")}}
    index = ts.schreiben(
        ausgabe, "Testseite: Gesamtalbum",
        "Ein vollständiges Album mit allen Widgets aus synthetischen Daten, als normaler Fall ohne Grenzfälle; "
        "gebaut mit fotoalbum.py build. Kartenkacheln vom lokalen Testserver (erfundene Landschaft).",
        [fall], [],
        extra_links='<p><a href="album.html">Album einzeln öffnen</a> (Hell/Dunkel nach System)</p>')
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
