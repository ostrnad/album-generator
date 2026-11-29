#!/usr/bin/env python3
"""Testseite für <album-stationen> erzeugen (ARCHITEKTUR.md 7.1, STATIONEN.md 15).

Aufruf:  python widgets/stationen/testseite.py <ausgabeordner>

Liest die Testfälle aus testdaten/faelle.toml, bereitet sie mit fotoalbum.stationen_daten auf wie der Bau des
Albums und schreibt die Testseite samt Fallseiten nach <ausgabeordner>. Dazu kommt ein kleines Beispielalbum,
gebaut mit `fotoalbum.py build`: Stationen (<album-abschnitt>), Karte (noch einklappbar per Checkbox) und Fotos.
Die Kacheln der Karte liefert der lokale Kachelserver der Wanderung; es geht nichts ins Internet.
"""
from __future__ import annotations

import importlib.util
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


def kachelserver():
    """Der lokale Kachelserver aus widgets/wanderung/testseite.py."""
    spec = importlib.util.spec_from_file_location("wanderung_testseite", HIER.parent / "wanderung" / "testseite.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul.Kachelserver()


def beispielalbum(ordner: Path, ausgabe: Path) -> None:
    """Album mit den Stationen aus README.md, einer Karte mit drei Wegpunkten und vier einfarbigen Fotos."""
    from PIL import Image, ImageDraw
    farben = [((214, 96, 77), (1200, 900)), ((86, 150, 214), (900, 1200)), ((112, 180, 98), (1000, 1000)),
              ((222, 186, 82), (1200, 800))]
    with kachelserver() as server:
        zeilen = ['titel = "Beispielalbum Stationen"', 'untertitel = "Synthetische Testdaten"',
                  "datum_von = 2026-08-04", "datum_bis = 2026-08-06", ""]
        for i, (farbe, groesse) in enumerate(farben, 1):
            im = Image.new("RGB", groesse, farbe)
            ImageDraw.Draw(im).text((40, 40), f"Foto {i}", fill=(255, 255, 255))
            im.save(ordner / f"foto-{i}.jpg", "JPEG", quality=85)
            zeilen += ["[[bild]]", f'datei = "foto-{i}.jpg"', f'unterschrift = "Foto {i}"', ""]
        for st in faelle_lesen()[0]["station"]:
            zeilen += ["[[station]]"] + [f"{k} = {fa.toml_str(str(v))}" for k, v in st.items()] + [""]
        zeilen += ["[karte]", f"kacheln = {fa.toml_str(server.vorlage)}", 'quelle = "Testkacheln"', ""]
        for i, (lat, lon) in enumerate([(47.27, 11.39), (47.29, 11.42), (47.26, 11.45)], 1):
            zeilen += ["[[wegpunkt]]", f'text = "Wegpunkt {i}"', f"lat = {lat}", f"lon = {lon}", ""]
        (ordner / "album.toml").write_text("\n".join(zeilen), encoding="utf-8")
        # eigener HOME, damit die Testkacheln nicht im Zwischenspeicher des Nutzers landen
        subprocess.run([sys.executable, str(fa.__file__), "build", str(ordner), "-o", str(ausgabe)], check=True,
                       env={**os.environ, "HOME": str(ordner)})


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    ausgabe.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        beispielalbum(Path(tmp), ausgabe / "beispielalbum.html")
    index = ts.schreiben(
        ausgabe, "Testseite: Stationen",
        "Stationen als Zeitleiste. Ohne JavaScript ist nichts zu sehen (G2′).",
        faelle(), KOMPONENTEN,
        extra_links='<p><a href="beispielalbum.html">Beispielalbum</a> (mit fotoalbum.py gebaut)</p>')
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
