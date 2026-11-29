#!/usr/bin/env python3
"""Testseite für <album-karte> erzeugen (ARCHITEKTUR.md 7.1, KARTE.md 15).

Aufruf:  python widgets/karte/testseite.py <ausgabeordner>

Liest die Testfälle aus testdaten/faelle.toml, bereitet sie mit fotoalbum.karte_daten auf wie der Bau des Albums
und schreibt die Testseite samt Fallseiten nach <ausgabeordner>. Dazu kommt ein kleines Beispielalbum, gebaut mit
`fotoalbum.py build`: Stationen und Karte (beide in <album-abschnitt>) und Fotos. Die Kacheln liefert der lokale
Kachelserver der Wanderung (erfundene Landschaft mit Aufschrift z/x/y); es geht nichts ins Internet.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "gemeinsam"))
import testseite as ts  # noqa: E402

fa = ts.fa
KOMPONENTEN = ["karte"]


def faelle_lesen() -> list[dict]:
    with open(HIER / "testdaten" / "faelle.toml", "rb") as f:
        return tomllib.load(f)["fall"]


def kachelserver():
    """Der lokale Kachelserver aus widgets/wanderung/testseite.py."""
    spec = importlib.util.spec_from_file_location("wanderung_testseite", HIER.parent / "wanderung" / "testseite.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul.Kachelserver()


def cfg(fall: dict, vorlage: str) -> dict:
    """Konfiguration wie aus der album.toml, mit dem lokalen Kachelserver."""
    return {"karte": {**fall.get("karte", {}), "kacheln": vorlage, "quelle": "Testkacheln"},
            "wegpunkt": fall["wegpunkt"]}


def faelle(vorlage: str) -> list[dict]:
    ergebnis = []
    for f in faelle_lesen():
        with contextlib.redirect_stdout(io.StringIO()):
            daten, b64 = fa.karte_daten(cfg(f, vorlage), zwischenspeicher=False)
        ergebnis.append({"name": f["name"], "beschreibung": f["beschreibung"],
                         "inhalt": '<div style="grid-column:1/-1"><album-karte data-daten="karte"></album-karte></div>',
                         "widget_daten": {"karte": daten}, "bloecke": [fa.eingebettet(daten["bild"], b64)]})
    return ergebnis


def beispielalbum(ordner: Path, ausgabe: Path, vorlage: str) -> None:
    """Album mit zwei Stationen, der Karte aus dem Fall 'route' und vier einfarbigen Fotos."""
    from PIL import Image, ImageDraw
    farben = [((214, 96, 77), (1200, 900)), ((86, 150, 214), (900, 1200)), ((112, 180, 98), (1000, 1000)),
              ((222, 186, 82), (1200, 800))]
    zeilen = ['titel = "Beispielalbum Karte"', 'untertitel = "Synthetische Testdaten"',
              "datum_von = 2026-08-04", "datum_bis = 2026-08-06", ""]
    for i, (farbe, groesse) in enumerate(farben, 1):
        im = Image.new("RGB", groesse, farbe)
        ImageDraw.Draw(im).text((40, 40), f"Foto {i}", fill=(255, 255, 255))
        im.save(ordner / f"foto-{i}.jpg", "JPEG", quality=85)
        zeilen += ["[[bild]]", f'datei = "foto-{i}.jpg"', f'unterschrift = "Foto {i}"', ""]
    zeilen += ["[[station]]", 'name = "Tag 1"', 'text = "Anreise und Aufstieg zur Hütte"', 'symbol = "bett"', "",
               "[[station]]", 'name = "Tag 2"', 'text = "Über den Grat ins Tal"', ""]
    zeilen += ["[karte]", f"kacheln = {fa.toml_str(vorlage)}", 'quelle = "Testkacheln"', ""]
    for w in faelle_lesen()[0]["wegpunkt"]:
        zeilen += ["[[wegpunkt]]"] + [f"{k} = {v.isoformat() if hasattr(v, 'isoformat') else fa.toml_str(v) if isinstance(v, str) else v}"
                                      for k, v in w.items()] + [""]
    (ordner / "album.toml").write_text("\n".join(zeilen), encoding="utf-8")
    # eigener HOME, damit die Testkacheln nicht im Zwischenspeicher des Nutzers landen
    subprocess.run([sys.executable, str(fa.__file__), "build", str(ordner), "-o", str(ausgabe)], check=True,
                   env={**os.environ, "HOME": str(ordner)})


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    ausgabe.mkdir(parents=True, exist_ok=True)
    with kachelserver() as server, tempfile.TemporaryDirectory() as tmp:
        alle = faelle(server.vorlage)
        beispielalbum(Path(tmp), ausgabe / "beispielalbum.html", server.vorlage)
    index = ts.schreiben(
        ausgabe, "Testseite: Karte",
        "Kartenbild mit nummerierten Wegpunkten aus synthetischen Kacheln (Aufschrift z/x/y). Ohne JavaScript ist "
        "nichts zu sehen (G2′).",
        alle, KOMPONENTEN,
        extra_links='<p><a href="beispielalbum.html">Beispielalbum</a> (mit fotoalbum.py gebaut)</p>')
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
