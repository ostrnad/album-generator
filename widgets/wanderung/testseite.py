#!/usr/bin/env python3
"""Testseite für <album-wanderung> erzeugen (ARCHITEKTUR.md 7.1, WANDERUNG.md 16).

Aufruf:  python widgets/wanderung/testseite.py <ausgabeordner>

Erzeugt die synthetischen Testdaten (testdaten/erzeugen.py), bereitet jede Wanderung mit fotoalbum.wanderung_daten
auf wie später der Bau und schreibt die Testseite samt Fallseiten nach <ausgabeordner>. Die Kacheln liefert ein
lokaler Kachelserver mit erfundener Landschaft; es geht nichts ins Internet. Die Wanderung ist noch nicht an die
album.toml angeschlossen; deshalb gibt es kein Beispielalbum.

Die Großansicht ist noch keine Component. Ein kleiner Ersatz auf den Fallseiten hört auf das Ereignis
"album-grossansicht" und zeigt das Foto.
"""
from __future__ import annotations

import contextlib
import html
import io
import json
import re
import shutil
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


# Ersatz für die Großansicht: hört auf "album-grossansicht" und zeigt das Bild mit Blättern und Schließen
GROSSANSICHT_JS = r"""
<script>
(function(){
var box=document.createElement("div"),liste=[],n=0;
box.style.cssText="position:fixed;inset:0;z-index:50;background:var(--lb-bg);display:none;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:16px";
box.innerHTML='<img style="max-width:100%;max-height:78vh;background:var(--mat);padding:14px;box-shadow:var(--mat-shadow)"><div class="u" style="color:var(--lb-muted)"></div>'+
  '<div style="display:flex;gap:12px"><button class="nav" data-r="-1" aria-label="Zurück">‹</button><button class="nav zu" aria-label="Schließen">×</button><button class="nav" data-r="1" aria-label="Weiter">›</button></div>'+
  '<div style="font-size:13px;color:var(--lb-muted)">Ersatz für die Großansicht (Testseite)</div>';
document.body.appendChild(box);
function zeig(){var b=liste[n];box.querySelector("img").src=AlbumEinbettung.bildUrl(b.bild)||"";
  box.querySelector(".u").textContent=(n+1)+" / "+liste.length+(b.unterschrift?" · "+b.unterschrift:"");box.style.display="flex"}
box.addEventListener("click",function(e){var t=e.target.closest("button");if(!t)return;
  if(t.classList.contains("zu")){box.style.display="none";return}
  n=(n+(+t.getAttribute("data-r"))+liste.length)%liste.length;zeig()});
document.addEventListener("album-grossansicht",function(e){liste=e.detail.bilder;n=e.detail.start;zeig()});
})();
</script>"""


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
        bloecke += [fa.eingebettet(f"wfoto-{i}", b["klein"]), fa.eingebettet(f"wgross-{i}", b["gross"])]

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
            "bloecke": bloecke + [fa.eingebettet(k, b64) for k, b64 in kachelbloecke] + [GROSSANSICHT_JS],
            "groesse": len(json.dumps(daten)),
        })
    return ergebnis


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp, Kachelserver() as server:
        alle = faelle(Path(tmp), server.vorlage)
    index = ts.schreiben(
        ausgabe, "Testseite: Wanderung",
        "Wanderungen aus synthetischen GPX-Dateien und der echten Bergfex-Tour, auf erfundenen Kartenkacheln "
        "(Höhenstufen mit Höhenlinien, Aufschrift z/x/y). Versetzte Kacheln oder eine falsch liegende Route fallen "
        "an den Höhenlinien auf. Ohne JavaScript zeigt das Widget nichts (G2′). "
        "Die Großansicht ist ein einfacher Ersatz der Testseite.",
        alle, ["wanderung"])
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
