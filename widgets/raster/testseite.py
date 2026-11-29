#!/usr/bin/env python3
"""Testseite für Raster, Galerie und Großansicht ohne JavaScript erzeugen (ARCHITEKTUR.md 7.1, RASTER.md 16).

Aufruf:  python widgets/raster/testseite.py <ausgabeordner>

Das Raster ist die Grundansicht, die der Bau schreibt. Jeder Testfall aus testdaten/faelle.toml ist deshalb ein
kleines Album, gebaut mit `fotoalbum.py build`; die Übersicht zeigt es in Handy- und Desktopbreite und ohne
JavaScript. Die Fotos erzeugt erzeugen.foto() der Wanderung, das Panorama der Erzeuger des Panoramas. Dazu kommt
ein Beispielalbum mit Stationen, Karte (lokaler Kachelserver, nichts geht ins Internet), Panorama und [galerie].
"""
from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HIER = Path(__file__).resolve().parent
WIDGETS = HIER.parent
sys.path.insert(0, str(WIDGETS / "gemeinsam"))
import testseite as ts  # noqa: E402

fa = ts.fa
KOMPONENTEN = ["raster"]


def _modul(name: str, pfad: Path):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def faelle_lesen() -> list[dict]:
    with open(HIER / "testdaten" / "faelle.toml", "rb") as f:
        return tomllib.load(f)["fall"]


def testfotos(ordner: Path, anzahl: int = 12, panorama: bool = True) -> None:
    """foto-1.jpg … foto-<anzahl>.jpg und panorama.jpg (Halbkreis) nach ordner."""
    erzeugen = _modul("wanderung_erzeugen", WIDGETS / "wanderung" / "testdaten" / "erzeugen.py")
    for n in range(1, anzahl + 1):
        if not (ordner / f"foto-{n}.jpg").exists():
            erzeugen.foto(ordner, n)
    if panorama and not (ordner / "panorama.jpg").exists():
        pano = _modul("panorama_erzeugen", WIDGETS / "panorama" / "testdaten" / "erzeugen.py")
        name, schwenk, bildwinkel, hoehe, _ = next(f for f in pano.FAELLE if f[0] == "halb-180")
        pano.panorama(schwenk, bildwinkel, hoehe).save(ordner / "panorama.jpg", "JPEG", quality=90)


def toml_wert(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return fa.toml_str(v)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {toml_wert(x)}" for k, x in v.items()) + " }"
    if isinstance(v, list):
        return "[\n" + "".join(f"  {toml_wert(x)},\n" for x in v) + "]"
    return str(v)


def album_toml(fall: dict, titel: str = "", zusatz: str = "") -> str:
    """album.toml eines Testfalls."""
    z = [f"titel = {fa.toml_str(titel or 'Raster: ' + fall['name'])}", ""]
    if fall.get("einstellungen"):
        z += ["[einstellungen]"] + [f"{k} = {toml_wert(v)}" for k, v in fall["einstellungen"].items()] + [""]
    for b in fall["bild"]:
        z += ["[[bild]]"] + [f"{k} = {toml_wert(v)}" for k, v in b.items()] + [""]
    if "galerie" in fall:
        z += ["[galerie]", f"bilder = {toml_wert(fall['galerie'])}", ""]
    return "\n".join(z) + zusatz


def bauen(ordner: Path, toml: str, ausgabe: Path | None = None) -> subprocess.CompletedProcess:
    """Album aus toml in ordner bauen (Fotos müssen dort liegen); eigener HOME für den Kachel-Zwischenspeicher."""
    (ordner / "album.toml").write_text(toml, encoding="utf-8")
    befehl = [sys.executable, str(fa.__file__), "build", str(ordner)] + (["-o", str(ausgabe)] if ausgabe else [])
    return subprocess.run(befehl, capture_output=True, text=True, env={**os.environ, "HOME": str(ordner)})


def mit_thema(seite: str, thema: str) -> str:
    """Seite fest hell oder dunkel (wie die Fallseiten der anderen Testseiten)."""
    return seite.replace('<html lang="de">', f'<html lang="de" data-theme="{thema}">', 1)


def beispielalbum(ordner: Path, ausgabe: Path, vorlage: str) -> None:
    """Album mit Stationen, Karte, Panorama und [galerie]."""
    testfotos(ordner)
    fall = {"name": "beispiel",
            "bild": [{"datei": f"foto-{n}.jpg", "unterschrift": f"Foto {n}", "datum": dt.date(2026, 8, n)} for n in range(1, 7)]
            + [{"datei": "panorama.jpg", "unterschrift": "Panorama", "panorama": True, "panorama_bildwinkel": 54}],
            "galerie": ["foto-2.jpg", "foto-1.jpg", "panorama.jpg", {"bild": "foto-4.jpg", "unterschrift": "Aus der Galerie"},
                        "foto-5.jpg", "foto-6.jpg"]}
    zusatz = "\n".join(["", "[[station]]", 'name = "Tag 1"', 'text = "Anreise"', 'symbol = "start"', "",
                        "[[station]]", 'name = "Tag 2"', 'text = "Auf den Berg"', 'symbol = "berg"', "",
                        "[karte]", f"kacheln = {fa.toml_str(vorlage)}", 'quelle = "Testkacheln"', "",
                        "[[wegpunkt]]", 'text = "Start"', "lat = 47.40", "lon = 11.00", "",
                        "[[wegpunkt]]", 'text = "Gipfel"', "lat = 47.42", "lon = 11.03", ""])
    erg = bauen(ordner, album_toml(fall, "Beispielalbum Raster", zusatz), ausgabe)
    if erg.returncode:
        sys.exit(erg.stdout + erg.stderr)


def faelle(ordner: Path) -> list[dict]:
    testfotos(ordner)
    ergebnis = []
    for f in faelle_lesen():
        erg = bauen(ordner, album_toml(f), ordner / f"{f['name']}.html")
        if erg.returncode:
            sys.exit(f"Fall {f['name']}: {erg.stdout}{erg.stderr}")
        seite = (ordner / f"{f['name']}.html").read_text(encoding="utf-8")
        ergebnis.append({"name": f["name"], "beschreibung": f["beschreibung"],
                         "seiten": {t: mit_thema(seite, t) for t in ("light", "dark")}})
    return ergebnis


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    ausgabe.mkdir(parents=True, exist_ok=True)
    kacheln = _modul("wanderung_testseite", WIDGETS / "wanderung" / "testseite.py").Kachelserver()
    with kacheln as server, tempfile.TemporaryDirectory() as tmp:
        with contextlib.redirect_stdout(io.StringIO()):
            alle = faelle(Path(tmp))
        (Path(tmp) / "beispiel").mkdir()
        beispielalbum(Path(tmp) / "beispiel", ausgabe / "beispielalbum.html", server.vorlage)
    index = ts.schreiben(
        ausgabe, "Testseite: Raster",
        "Fotoraster mit Galerie; ein Klick öffnet die Großansicht, ohne JavaScript die einfache per :target. "
        "Jeder Fall ist ein mit fotoalbum.py gebautes Album.",
        alle, KOMPONENTEN,
        extra_links='<p><a href="beispielalbum.html">Beispielalbum</a> (Stationen, Karte, Panorama, [galerie])</p>')
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
