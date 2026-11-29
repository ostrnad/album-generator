#!/usr/bin/env python3
"""Synthetische Testdaten für <album-wanderung> erzeugen (deterministisch, ohne Zufall und ohne Netz).

- Eine erfundene Landschaft: Höhe als Summe weicher Wellen über Web-Mercator-Koordinaten. Sie liefert die Höhen
  der GPX-Dateien und das Bild der Kartenkacheln, so dass Karte und Höhenprofil zueinander passen.
- Kacheln (kachel()): die Landschaft in Höhenstufen mit Höhenlinien, dazu ein feiner Rand und die Aufschrift
  z/x/y. Weil die Landschaft über Kachelgrenzen und Zoomstufen hinweg stetig ist, fällt jede falsch gesetzte
  Kachel sofort auf.
- GPX-Dateien (gpx_schreiben()): mehrtägige Tour, ohne Höhe und Zeit, zwei Stücke, zwei Spuren, nur Route.
- Fotos (foto()): einfarbige Flächen mit Nummer in verschiedenen Seitenverhältnissen.

Aufruf:  python erzeugen.py <ordner>   schreibt die GPX-Dateien und Fotos nach <ordner> und eine Probekachel
"""
from __future__ import annotations

import datetime as dt
import io
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HIER = Path(__file__).resolve().parent
BERGFEX = HIER / "Natz_-_Schabs_Apfelweg.gpx"  # echte Tour, Referenz für Bergfex-Angaben (WANDERUNG.md 4.3)

# Mittelpunkt der erfundenen Touren (irgendwo in den Alpen)
MITTE = (47.40, 11.00)
M_PRO_GRAD = 111195.0


# ── Landschaft ──

def hoehe(lat: float, lon: float) -> float:
    """Höhe in Metern; stetig, weich, überall definiert."""
    y = lat * M_PRO_GRAD / 1000                       # km
    x = lon * M_PRO_GRAD * math.cos(math.radians(MITTE[0])) / 1000
    h = 1500
    h += 520 * math.sin(x / 2.9 + 0.7) * math.cos(y / 3.7 - 0.4)
    h += 260 * math.sin(x / 1.3 + y / 1.9 + 1.1)
    h += 110 * math.cos(x / 0.61 - y / 0.83)
    h += 45 * math.sin(x / 0.27 + 2.0) * math.sin(y / 0.31 + 0.5)
    return h


STUFEN = [(222, 230, 207), (226, 232, 212), (230, 234, 217), (234, 237, 222), (238, 239, 227), (242, 242, 233),
          (236, 233, 222), (230, 226, 214)]


def _pixel(im: Image.Image):
    """Pixelwerte als flache Folge (getdata ist ab Pillow 12 veraltet)."""
    return getattr(im, "get_flattened_data", im.getdata)()


def kachel(z: int, x: int, y: int) -> bytes:
    """Kachel z/x/y als PNG."""
    # Höhe in Blöcken zu 8 px an deren Mitte abtasten, mit einem Block Überstand je Seite; nach dem weichen
    # Vergrößern liegt jeder Wert genau auf seiner Pixelmitte, so passen Nachbarkacheln nahtlos aneinander.
    raster, n = 34, 2 ** z
    werte = []
    for j in range(raster):
        for i in range(raster):
            wx = (x + ((i - 1) + 0.5) * 8 / 256) / n
            wy = (y + ((j - 1) + 0.5) * 8 / 256) / n
            lon = wx * 360 - 180
            lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * wy))))
            werte.append(hoehe(lat, lon))
    roh = Image.new("F", (raster, raster))
    roh.putdata(werte)
    fein = roh.resize((raster * 8, raster * 8), Image.BILINEAR).crop((8, 8, 264, 264))
    stufen = [max(0, min(255, int(h // 100))) for h in _pixel(fein)]
    stufe = Image.new("L", (256, 256))
    stufe.putdata(stufen)
    farbig = Image.new("RGB", (256, 256))
    farbig.putdata([STUFEN[v % len(STUFEN)] for v in stufen])
    kanten = stufe.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v else 0)
    linie = Image.new("RGB", (256, 256), (190, 172, 140))
    farbig.paste(linie, mask=kanten)
    d = ImageDraw.Draw(farbig)
    d.rectangle((0, 0, 255, 255), outline=(205, 210, 200))
    d.text((6, 4), f"{z}/{x}/{y}", fill=(150, 150, 140))
    buf = io.BytesIO()
    farbig.save(buf, "PNG")
    return buf.getvalue()


# ── Touren ──

def _von_metern(dx: float, dy: float) -> tuple[float, float]:
    return MITTE[0] + dy / M_PRO_GRAD, MITTE[1] + dx / (M_PRO_GRAD * math.cos(math.radians(MITTE[0])))


def _weg(stuetzen: list[tuple[float, float]], abstand: float = 12.0, wellen: float = 25.0) -> list[tuple[float, float]]:
    """Weicher Weg durch Stützpunkte (Meter um MITTE), als Catmull-Rom-Kurve mit leichtem Schlängeln."""
    p = [stuetzen[0]] + stuetzen + [stuetzen[-1]]
    aus = []
    for k in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[k - 1], p[k], p[k + 1], p[k + 2]
        laenge = math.dist(p1, p2)
        schritte = max(2, int(laenge / abstand))
        for s in range(schritte):
            t = s / schritte
            t2, t3 = t * t, t * t * t
            q = [0.5 * ((2 * p1[i]) + (-p0[i] + p2[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2
                        + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3) for i in (0, 1)]
            aus.append((q[0], q[1]))
    aus.append(stuetzen[-1])
    # Schlängeln quer zur Richtung, damit der Weg nicht zu glatt aussieht
    ergebnis = []
    for i, (x, y) in enumerate(aus):
        a, b = aus[max(0, i - 1)], aus[min(len(aus) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1
        w = wellen * math.sin(i / 9.0) * math.sin(i / 23.0)
        ergebnis.append((x - dy / l * w, y + dx / l * w))
    return ergebnis


# Stützpunkte in Metern östlich/nördlich von MITTE
TOUR = {
    "tag1": [(-7800, 4200), (-6600, 3300), (-5200, 3500), (-3900, 2600), (-2800, 1500), (-1500, 1200)],
    "tag2": [(-1500, 1200), (-600, 300), (500, 600), (1400, -300), (2100, -1300), (3300, -1800)],
    "tag3": [(3300, -1800), (4300, -2900), (5600, -3300), (6400, -4400), (7500, -5000), (8600, -5600)],
}
# Startzeit je Tag (UTC) und Gehgeschwindigkeit in m/s
START = {"tag1": dt.datetime(2026, 8, 4, 7, 30, tzinfo=dt.timezone.utc),
         "tag2": dt.datetime(2026, 8, 5, 7, 0, tzinfo=dt.timezone.utc),
         "tag3": dt.datetime(2026, 8, 6, 7, 15, tzinfo=dt.timezone.utc)}
TEMPO = 1.0


def tour_punkte(name: str) -> list[tuple[float, float, float, dt.datetime]]:
    """Punkte (lat, lon, Höhe, Zeit) einer Etappe der erfundenen Dreitagestour."""
    weg = _weg(TOUR[name])
    zeit, aus = START[name], []
    for i, (x, y) in enumerate(weg):
        if i:
            zeit += dt.timedelta(seconds=round(math.dist(weg[i - 1], (x, y)) / TEMPO
                                               + (240 if i % 150 == 0 else 0)))  # ab und zu eine Pause
        lat, lon = _von_metern(x, y)
        aus.append((lat, lon, hoehe(lat, lon), zeit))
    return aus


def runde_punkte() -> list[tuple[float, float]]:
    """Kleine Runde (ohne Höhe und Zeit)."""
    aus = []
    for i in range(240):
        a = i / 240 * 2 * math.pi
        r = 900 + 180 * math.sin(3 * a)
        aus.append(_von_metern(-4000 + r * math.cos(a), -3000 + r * 0.8 * math.sin(a)))
    aus.append(aus[0])
    return aus


def _trkpt(tag: str, p, mit_hoehe: bool = True, mit_zeit: bool = True) -> str:
    inhalt = ""
    if mit_hoehe and len(p) > 2:
        inhalt += f"<ele>{p[2]:.1f}</ele>"
    if mit_zeit and len(p) > 3:
        inhalt += f"<time>{p[3].strftime('%Y-%m-%dT%H:%M:%SZ')}</time>"
    return f'<{tag} lat="{p[0]:.6f}" lon="{p[1]:.6f}">{inhalt}</{tag}>'


def _gpx(inhalt: str) -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<gpx version="1.1" creator="erzeugen.py" xmlns="http://www.topografix.com/GPX/1/1">\n'
            f"{inhalt}\n</gpx>\n")


def gpx_schreiben(ordner: Path) -> dict[str, Path]:
    """Schreibt alle synthetischen GPX-Dateien nach ordner; Rückgabe: Name -> Pfad."""
    ordner.mkdir(parents=True, exist_ok=True)
    dateien = {}

    def schreiben(name, text):
        pfad = ordner / f"{name}.gpx"
        pfad.write_text(_gpx(text), encoding="utf-8")
        dateien[name] = pfad

    titel = {"tag1": "Parkplatz – Berghütte", "tag2": "Über den Grat zur Alpe", "tag3": "Alpe – Talstation"}
    for name in TOUR:
        pkt = "".join(_trkpt("trkpt", p) for p in tour_punkte(name))
        schreiben(name, f"<trk><name>{titel[name]}</name><trkseg>{pkt}</trkseg></trk>")

    pkt = "".join(_trkpt("trkpt", p) for p in runde_punkte())
    schreiben("ohne-hoehe-zeit", f"<trk><name>Runde ohne Höhe und Zeit</name><trkseg>{pkt}</trkseg></trk>")

    # zwei Stücke: Tag 2 mit einer Lücke von etwa 400 m in der Mitte (Aufzeichnung pausiert)
    t2 = tour_punkte("tag2")
    mitte = len(t2) // 2
    a = "".join(_trkpt("trkpt", p) for p in t2[:mitte])
    b = "".join(_trkpt("trkpt", p) for p in t2[mitte + 35:])
    schreiben("zwei-stuecke", f"<trk><name>Zwei Stücke</name><trkseg>{a}</trkseg><trkseg>{b}</trkseg></trk>")

    # zwei Spuren: Tag 3 als erste Spur, Tag 1 als zweite (die nicht verwendet werden darf)
    a = "".join(_trkpt("trkpt", p) for p in tour_punkte("tag3"))
    b = "".join(_trkpt("trkpt", p) for p in tour_punkte("tag1"))
    schreiben("zwei-spuren", f"<trk><name>Erste Spur</name><trkseg>{a}</trkseg></trk>"
                             f"<trk><name>Zweite Spur</name><trkseg>{b}</trkseg></trk>")

    # nur Route: wenige geplante Punkte mit Höhe, ohne Zeit, Name in metadata
    t1 = tour_punkte("tag1")
    pkt = "".join(_trkpt("rtept", p, mit_zeit=False) for p in t1[::25] + [t1[-1]])
    schreiben("nur-rte", f"<metadata><name>Geplante Route</name></metadata><rte>{pkt}</rte>")
    return dateien


# ── Fotos ──

FARBEN = [(214, 96, 77), (86, 150, 214), (112, 180, 98), (222, 186, 82), (150, 110, 190), (70, 160, 160),
          (200, 120, 160), (120, 130, 140)]
FORMATE = [(1200, 800), (800, 1200), (1000, 1000), (1200, 900), (900, 1200), (1400, 800)]


def foto(ordner: Path, nummer: int, gps: tuple[float, float] | None = None, zeit: dt.datetime | None = None) -> Path:
    """Einfarbiges Testfoto mit großer Nummer; mit gps (lat, lon) und zeit auch mit diesen EXIF-Angaben (für init)."""
    ordner.mkdir(parents=True, exist_ok=True)
    w, h = FORMATE[(nummer - 1) % len(FORMATE)]
    im = Image.new("RGB", (w, h), FARBEN[(nummer - 1) % len(FARBEN)])
    d = ImageDraw.Draw(im)
    d.rectangle((40, 40, w - 41, h - 41), outline=(255, 255, 255), width=6)
    d.text((70, 60), f"Foto {nummer}", fill=(255, 255, 255), font_size=min(w, h) // 6)
    pfad = ordner / f"foto-{nummer}.jpg"
    exif = Image.Exif()
    if zeit:
        exif.get_ifd(0x8769)[36867] = zeit.strftime("%Y:%m:%d %H:%M:%S")
    if gps:
        def dms(v):
            v = abs(v)
            g, m = int(v), int(abs(v) * 60) % 60
            return (float(g), float(m), round((v - g - m / 60) * 3600, 4))
        exif.get_ifd(0x8825).update({1: "N" if gps[0] >= 0 else "S", 2: dms(gps[0]),
                                     3: "E" if gps[1] >= 0 else "W", 4: dms(gps[1])})
    im.save(pfad, "JPEG", quality=85, exif=exif.tobytes())
    return pfad


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ordner = Path(sys.argv[1])
    for name, pfad in gpx_schreiben(ordner).items():
        print(f"{pfad}")
    for i in range(1, 7):
        print(foto(ordner, i))
    z, (x, y) = 14, (8692, 5756)
    (ordner / f"kachel-{z}-{x}-{y}.png").write_bytes(kachel(z, x, y))


if __name__ == "__main__":
    main()
