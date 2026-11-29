#!/usr/bin/env python3
"""Testseite für <album-wanderung> erzeugen (ARCHITEKTUR.md 7.1, WANDERUNG.md 16).

Aufruf:  python widgets/wanderung/testseite.py <ausgabeordner>

Erzeugt die synthetischen Testdaten (testdaten/erzeugen.py), bereitet jede Wanderung mit fotoalbum.wanderung_daten
auf wie später der Bau und schreibt die Testseite samt Fallseiten nach <ausgabeordner>. Die Kacheln liefert ein
lokaler Kachelserver mit erfundener Landschaft; es geht nichts ins Internet. Dazu kommt ein Beispielalbum mit der
Dreitagestour, erzeugt mit `fotoalbum.py init` und gebaut mit `fotoalbum.py build`.

Fotos der Tour öffnen die Großansicht <album-grossansicht> (GROSSANSICHT.md) über das Ereignis
"album-grossansicht"; die großen Bilder stehen wie Fotos außerhalb der Galerie in <script>-Blöcken.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import html
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "gemeinsam"))
sys.path.insert(0, str(HIER / "testdaten"))
import testseite as ts  # noqa: E402
import erzeugen  # noqa: E402

fa = ts.fa


class Kachelserver:
    """Lokaler HTTP-Server, der /{z}/{x}/{y}.png aus erzeugen.kachel() liefert."""

    def __init__(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                m = re.fullmatch(r"/(\d+)/(\d+)/(\d+)\.png", self.path)
                if not m:
                    self.send_error(404)
                    return
                daten = erzeugen.kachel(*map(int, m.groups()))
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(daten)))
                self.end_headers()
                self.wfile.write(daten)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.vorlage = f"http://127.0.0.1:{self.server.server_address[1]}/{{z}}/{{x}}/{{y}}.png"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.server.shutdown()


def gipfel(pfad: Path, versatz: float = 0.0002) -> tuple[float, float]:
    """Koordinate nahe dem höchsten Punkt einer GPX-Datei (etwa 20 m daneben), für einen Halt mit lat/lon."""
    g = fa.gpx_lesen(pfad)
    p = max((p for s in g["stuecke"] for p in s if p[2] is not None), key=lambda p: p[2])
    return round(p[0] + versatz, 6), round(p[1], 6)


def faelle(ordner: Path, kacheln: str) -> list[dict]:
    gpx = erzeugen.gpx_schreiben(ordner)
    gpx["bergfex"] = ordner / erzeugen.BERGFEX.name
    shutil.copyfile(erzeugen.BERGFEX, gpx["bergfex"])
    # Fotos: alle Fälle teilen sich dieselben acht Testfotos
    unterschriften = ["Aufstieg durch den Wald", "Bachquerung", "Letzter Anstieg vor dem Grat", "Fast oben",
                      "Blick zurück ins Tal", "Morgenstimmung am Grat", "Abstieg ins Tal", "Frühstück auf der Alpe"]
    fotos, bloecke = {}, []
    for i, u in enumerate(unterschriften, 1):
        b = fa.bild_verarbeiten(erzeugen.foto(ordner, i), dict(fa.DEFAULTS))
        fotos[f"foto-{i}.jpg"] = {"vorschau": f"wfoto-{i}", "gross": f"wgross-{i}", "breite": b["w"], "hoehe": b["h"],
                                  "unterschrift": u}
        bloecke += [fa.eingebettet(f"wfoto-{i}", b["klein"]), fa.eingebettet(f"wgross-{i}", b["voll"])]

    def foto(nr, km, etappe=None, **extra):
        f = {"bild": f"foto-{nr}.jpg", "km": km, **extra}
        if etappe:
            f["etappe"] = etappe
        return f

    berg_lat, berg_lon = gipfel(gpx["tag2"])
    natz_lat, natz_lon = gipfel(gpx["bergfex"])
    konfig = [
        ("bergfex", "Echte Bergfex-Tour Natz – Schabs (eintägig): Kennzahlen aus den Bergfex-Angaben, ein Halt per "
                    "lat/lon am höchsten Punkt, Start und Ziel aus von/bis",
         {"titel": "Natz – Schabs, Apfelweg",
          "etappe": [{"gpx": gpx["bergfex"].name, "von": "Natz", "bis": "Natz", "datum": "2026-06-14"}],
          "halt": [{"km": 2.7, "titel": "Rast", "text": "Brotzeit mit Blick ins Tal", "symbol": "tasse"},
                   {"lat": natz_lat, "lon": natz_lon, "titel": "Höchster Punkt", "text": "901 m", "symbol": "berg"},
                   {"km": 5.6, "titel": "Hofschank", "symbol": "haus"}],
          "foto": [foto(1, 0.9), foto(2, 1.4), foto(3, 3.4), foto(4, 3.9, unterschrift="Fast oben (eigene Unterschrift)"),
                   foto(5, 6.6)]}),
        ("mehrtaegig", "Erfundene Dreitagestour: Gesamt und Tage, Übernachtungen und Ziel aus von/bis, Gipfel per lat/lon",
         {"titel": "Über den Grat zur Alpe",
          "etappe": [{"gpx": "tag1.gpx", "datum": "2026-08-04", "von": "Parkplatz", "bis": "Berghütte"},
                     {"gpx": "tag2.gpx", "datum": "2026-08-05", "von": "Berghütte", "bis": "Alpe"},
                     {"gpx": "tag3.gpx", "titel": "Abstieg", "datum": "2026-08-06", "von": "Alpe", "bis": "Talstation"}],
          "halt": [{"etappe": 1, "km": 2.7, "titel": "Rast", "text": "Brotzeit mit Blick ins Tal", "symbol": "tasse"},
                   {"etappe": 2, "km": 3.0, "titel": "Mittagspause", "text": "Am Sattel, windgeschützt", "symbol": "tasse"},
                   {"lat": berg_lat, "lon": berg_lon, "titel": "Gipfel", "symbol": "berg"},
                   {"etappe": 3, "km": 3.4, "titel": "Pass", "symbol": "berg"},
                   {"etappe": 3, "km": 5.0, "text": "Brunnen und Bank"}],
          "foto": [foto(1, 0.9, 1), foto(2, 1.5, 1), foto(3, 3.5, 1), foto(6, 2.0, 2), foto(5, 4.6, 2),
                   foto(8, 1.1, 3), foto(7, 6.1, 3)]}),
        ("ohne-hoehe-zeit", "Runde ohne Höhe und Zeit, Kennzahlen selbst berechnet: nur die Strecke; kein Höhenprofil",
         {"titel": "Runde ohne Höhe und Zeit", "eigene_kennzahlen": True, "zoom_stufen": [0, 1, 2],
          "etappe": [{"gpx": "ohne-hoehe-zeit.gpx"}],
          "halt": [{"km": 2.0, "titel": "Bank", "symbol": "punkt"}],
          "foto": [foto(4, 1.0), foto(5, 4.2)]}),
        ("zwei-stuecke", "Spur aus zwei Stücken: die Lücke wird auf der Karte nicht überbrückt; km und Profil laufen weiter",
         {"titel": "Zwei Stücke", "etappe": [{"gpx": "zwei-stuecke.gpx", "von": "Berghütte", "bis": "Alpe"}],
          "foto": [foto(6, 2.4), foto(3, 3.2)]}),
        ("nur-rte", "Nur Route (rte) ohne Zeit und ohne Grundkarte (grundkarte = false); Name in metadata",
         {"titel": "Geplante Route", "grundkarte": False, "etappe": [{"gpx": "nur-rte.gpx", "von": "Parkplatz"}],
          "foto": [foto(1, 1.2), foto(2, 4.0)]}),
        ("zwei-spuren", "GPX mit zwei Spuren: Hinweis beim Aufbereiten, nur die erste Spur wird verwendet",
         {"titel": "Zwei Spuren", "etappe": [{"gpx": "zwei-spuren.gpx"}], "foto": [foto(7, 4.0)]}),
    ]
    ergebnis, nr = [], 1
    for name, beschreibung, w in konfig:
        w = dict(w, kacheln=kacheln)
        ausgabe = io.StringIO()
        with contextlib.redirect_stdout(ausgabe):
            daten, kachelbloecke = fa.wanderung_daten(w, ordner, fotos, nr, zwischenspeicher=False)
        meldungen = ausgabe.getvalue().strip()
        print(f"  {name}: {meldungen}")
        nr += len(kachelbloecke)
        ergebnis.append({
            "name": name,
            "beschreibung": beschreibung + (f" – Aufbereitung: {meldungen}" if meldungen else ""),
            "inhalt": '<section style="grid-column:1/-1"><album-wanderung data-daten="wanderung-1"></album-wanderung></section>',
            "widget_daten": {"wanderung-1": daten},
            "bloecke": bloecke + [fa.eingebettet(k, b64) for k, b64 in kachelbloecke] + ["<album-grossansicht></album-grossansicht>"],
        })
    return ergebnis


def beispielalbum(ordner: Path, ausgabe: Path, kacheln: str) -> None:
    """Album mit der Dreitagestour: init schlägt Wanderung und Fotos vor, dazu von/bis, ein Halt und eine [galerie],
    in der ein Foto der Tour fehlt (es steht dann nur in der Tour)."""
    for name, pfad in erzeugen.gpx_schreiben(ordner).items():
        if name not in ("tag1", "tag2", "tag3"):
            pfad.unlink()
    unterschriften = ["Aufstieg durch den Wald", "Letzter Anstieg vor dem Grat", "Morgenstimmung am Grat",
                      "Abstieg ins Tal", "Am See"]
    stellen = [("tag1", 200), ("tag2", 300), ("tag2", 450), ("tag3", 400), None]
    for i, stelle in enumerate(stellen, 1):
        p = erzeugen.tour_punkte(stelle[0])[stelle[1]] if stelle else None
        erzeugen.foto(ordner, i, p[:2] if p else None, p[3] if p else dt.datetime(2026, 8, 7, 9, 0))
    subprocess.run([sys.executable, str(fa.__file__), "init", str(ordner)], check=True, stdout=subprocess.DEVNULL)
    t = (ordner / "album.toml").read_text(encoding="utf-8")
    t = t.replace('titel = "' + ordner.name + '"', 'titel = "Beispielalbum Wanderung"', 1)
    t = t.replace("[karte]\nanzeigen = true", "[karte]\nanzeigen = false")
    t = t.replace(f"# kacheln = {fa.toml_str(fa.WANDERUNG_DEFAULTS['kacheln'])}", f"kacheln = {fa.toml_str(kacheln)}")
    t = t.replace('titel = "Parkplatz – Berghütte"', 'titel = "Über den Grat zur Alpe"')
    for nr, (von, bis) in enumerate([("Parkplatz", "Berghütte"), ("Berghütte", "Alpe"), ("Alpe", "Talstation")], 1):
        t = t.replace(f'gpx = "tag{nr}.gpx"\ntitel = "Tag {nr}"',
                      f'gpx = "tag{nr}.gpx"\ntitel = "Tag {nr}"\nvon = "{von}"\nbis = "{bis}"')
    for nr, u in enumerate(unterschriften, 1):
        t = t.replace(f'datei = "foto-{nr}.jpg"\nunterschrift = ""', f'datei = "foto-{nr}.jpg"\nunterschrift = "{u}"')
    lat, lon = gipfel(ordner / "tag2.gpx")
    t += ("\n[[wanderung.halt]]\netappe = 1\nkm = 2.7\ntitel = \"Rast\"\ntext = \"Brotzeit mit Blick ins Tal\"\n"
          "symbol = \"tasse\"\n\n[[wanderung.halt]]\n"
          f"lat = {lat}\nlon = {lon}\ntitel = \"Gipfel\"\nsymbol = \"berg\"\n"
          '\n[galerie]\nbilder = ["foto-1.jpg", "foto-2.jpg", "foto-4.jpg", "foto-5.jpg"]\n')
    (ordner / "album.toml").write_text(t, encoding="utf-8")
    # eigener HOME, damit die Testkacheln nicht im Zwischenspeicher des Nutzers landen
    subprocess.run([sys.executable, str(fa.__file__), "build", str(ordner), "-o", str(ausgabe)], check=True,
                   env={**os.environ, "HOME": str(ordner)})


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    ausgabe.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tmp2, Kachelserver() as server:
        alle = faelle(Path(tmp), server.vorlage)
        beispielalbum(Path(tmp2), ausgabe / "beispielalbum.html", server.vorlage)
    index = ts.schreiben(
        ausgabe, "Testseite: Wanderung",
        "Wanderungen aus synthetischen GPX-Dateien und der echten Bergfex-Tour, auf erfundenen Kartenkacheln "
        "(Höhenstufen mit Höhenlinien, Aufschrift z/x/y). Versetzte Kacheln oder eine falsch liegende Route fallen "
        "an den Höhenlinien auf. Ohne JavaScript zeigt das Widget nichts (G2′). "
        "Fotos öffnen die Großansicht <album-grossansicht>.",
        alle, ["wanderung", "grossansicht"],
        extra_links='<p><a href="beispielalbum.html">Beispielalbum</a> (mit fotoalbum.py init und build erzeugt)</p>')
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
