#!/usr/bin/env python3
"""Synthetisches Gesamtalbum erzeugen: alle Widgets in einem Album, als normaler „Gut-Fall“ ohne Grenzfälle.

Eine erfundene Ferienwoche in den Bergen (3.–9. August 2026):

- 13 Fotos mit GPS und Aufnahmezeit, Unterschrift und Datum (Erzeuger der Wanderung, erzeugen.foto)
- 2 Panoramen (180° und 240°, Bildwinkel 54°; Erzeuger des Panoramas)
- 6 Stationen, eine Karte mit 6 verbundenen Wegpunkten
- 3 Wanderungen auf der erfundenen Landschaft der Wanderung (Höhe und Zeit in jeder GPX-Datei):
  die Dreitagestour (tag1–tag3, mit von/bis und zwei Halten), eine Gipfeltour und eine Runde um den See

Alles ist deterministisch und kommt ohne Netz aus; die Kartenkacheln liefert der lokale Kachelserver der
Wanderung (Vorlage als Argument). Die album.toml wird hier vollständig geschrieben, nicht von init.

Aufruf:  python erzeugen.py <ordner> <kachel-vorlage>
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import math
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
WIDGETS = HIER.parents[1]
sys.path.insert(0, str(WIDGETS.parent))
import fotoalbum as fa  # noqa: E402


def _modul(name: str, pfad: Path):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


wd = _modul("wanderung_erzeugen", WIDGETS / "wanderung" / "testdaten" / "erzeugen.py")
pano = _modul("panorama_erzeugen", WIDGETS / "panorama" / "testdaten" / "erzeugen.py")

UTC = dt.timezone.utc

# Weitere Touren (Stützpunkte in Metern östlich/nördlich von wd.MITTE), mit Startzeit; die Dreitagestour
# kommt aus dem Erzeuger der Wanderung (wd.TOUR).
GIPFEL = [(-8600, 4900), (-9300, 5900), (-9700, 7000), (-10600, 7700), (-11300, 8600)]
SEE_MITTE, SEE_R = (-3600, -3400), 1400
SEE = [(SEE_MITTE[0] + SEE_R * math.cos(a) * 1.2, SEE_MITTE[1] + SEE_R * math.sin(a))
       for a in (math.radians(-90 + 360 * i / 10) for i in range(11))]
START = {"gipfel": dt.datetime(2026, 8, 7, 8, 0, tzinfo=UTC), "see": dt.datetime(2026, 8, 8, 9, 30, tzinfo=UTC)}
FERIENWOHNUNG = (-8600, 4900)


def punkte(stuetzen: list[tuple[float, float]], start: dt.datetime) -> list[tuple[float, float, float, dt.datetime]]:
    """Punkte (lat, lon, Höhe, Zeit) eines Weges durch die Stützpunkte, 1 m/s mit gelegentlicher Pause."""
    weg = wd._weg(stuetzen)
    zeit, aus = start, []
    for i, (x, y) in enumerate(weg):
        if i:
            zeit += dt.timedelta(seconds=round(math.dist(weg[i - 1], (x, y)) / wd.TEMPO + (240 if i % 150 == 0 else 0)))
        lat, lon = wd._von_metern(x, y)
        aus.append((lat, lon, wd.hoehe(lat, lon), zeit))
    return aus


def km_bis(pkt: list, k: int) -> float:
    """Strecke vom Anfang bis Punkt k in km, auf 0,1 km gerundet."""
    return round(sum(fa.entfernung_km(pkt[i - 1][:2], pkt[i][:2]) for i in range(1, k + 1)), 1)


def gpx(ordner: Path, name: str, titel: str, pkt: list) -> None:
    inhalt = "".join(wd._trkpt("trkpt", p) for p in pkt)
    (ordner / f"{name}.gpx").write_text(wd._gpx(f"<trk><name>{titel}</name><trkseg>{inhalt}</trkseg></trk>"),
                                        encoding="utf-8")


def koord(p) -> str:
    return f"lat = {p[0]:.5f}\nlon = {p[1]:.5f}"


def erzeugen(ordner: Path, kacheln: str) -> Path:
    """Schreibt Fotos, Panoramen, GPX-Dateien und album.toml nach ordner; Rückgabe: Pfad der album.toml."""
    ordner.mkdir(parents=True, exist_ok=True)
    s = fa.toml_str

    # ── Touren ──
    touren = {n: wd.tour_punkte(n) for n in ("tag1", "tag2", "tag3")}
    touren["gipfel"] = punkte(GIPFEL, START["gipfel"])
    touren["see"] = punkte(SEE, START["see"])
    titel = {"tag1": "Parkplatz – Berghütte", "tag2": "Über den Grat zur Alpe", "tag3": "Alpe – Talstation",
             "gipfel": "Auf den Hausberg", "see": "Runde um den See"}
    for n, pkt in touren.items():
        gpx(ordner, n, titel[n], pkt)

    # ── Fotos: (Unterschrift, Tour und Anteil der Strecke – oder fester Ort und Zeit) ──
    fw = wd._von_metern(*FERIENWOHNUNG)
    fotos = [
        ("Ankunft in der Ferienwohnung", None, fw, dt.datetime(2026, 8, 3, 16, 10)),
        ("Aufstieg durch den Wald", ("tag1", 0.35), None, None),
        ("Kurz vor der Berghütte", ("tag1", 0.85), None, None),
        ("Morgenstimmung am Grat", ("tag2", 0.3), None, None),
        ("Blick zurück zur Hütte", ("tag2", 0.55), None, None),
        ("Abstieg über die Almwiesen", ("tag3", 0.3), None, None),
        ("Fast an der Talstation", ("tag3", 0.8), None, None),
        ("Steiler Pfad zum Hausberg", ("gipfel", 0.4), None, None),
        ("Gipfelkreuz", ("gipfel", 0.98), None, None),
        ("Am Seeufer", ("see", 0.15), None, None),
        ("Steg am Nordufer", ("see", 0.5), None, None),
        ("Abendlicht über dem See", ("see", 0.8), None, None),
        ("Abschied vom Tal", None, wd._von_metern(-8400, 4700), dt.datetime(2026, 8, 9, 10, 45)),
    ]
    bilder, tourfotos = [], {n: [] for n in touren}
    for nr, (unterschrift, stelle, ort, zeit) in enumerate(fotos, 1):
        if stelle:
            pkt = touren[stelle[0]]
            k = round(stelle[1] * (len(pkt) - 1))
            ort, zeit = pkt[k][:2], pkt[k][3].replace(tzinfo=None)
            tourfotos[stelle[0]].append((f"foto-{nr}.jpg", km_bis(pkt, k)))
        wd.foto(ordner, nr, ort, zeit)
        bilder.append((f"foto-{nr}.jpg", unterschrift, zeit.date(), False))
    # Panoramen nach Datum einsortieren: Grat (5.8.) und Hausberg (7.8.)
    for datei, schwenk, unterschrift, datum, nach in [
            ("panorama-grat.jpg", 180, "Rundblick vom Grat", dt.date(2026, 8, 5), "foto-5.jpg"),
            ("panorama-hausberg.jpg", 240, "Aussicht vom Hausberg", dt.date(2026, 8, 7), "foto-9.jpg")]:
        pano.panorama(schwenk, 54, 900).save(ordner / datei, "JPEG", quality=90)
        i = next(k for k, b in enumerate(bilder) if b[0] == nach)
        bilder.insert(i + 1, (datei, unterschrift, datum, True))

    # ── album.toml ──
    z = ['titel = "Eine Woche in den Bergen"', 'untertitel = "Synthetisches Gesamtalbum mit allen Widgets"',
         "datum_von = 2026-08-03", "datum_bis = 2026-08-09", 'ausgabe = "album.html"', ""]
    for datei, unterschrift, datum, ist_pano in bilder:
        z += ["[[bild]]", f"datei = {s(datei)}", f"unterschrift = {s(unterschrift)}", f"datum = {datum.isoformat()}"]
        if ist_pano:
            z += ["panorama = true", "panorama_bildwinkel = 54.0"]
        z.append("")

    for name, text, symbol in [
            ("3. August", "Anreise mit der Bahn, Ferienwohnung am Dorfrand", "haus"),
            ("4. August", "Dreitagestour: vom Parkplatz zur Berghütte", "start"),
            ("5. August", "Über den Grat zur Alpe", "berg"),
            ("6. August", "Abstieg zur Talstation, mit dem Bus zurück", "bett"),
            ("7. August", "Auf den Hausberg", "flagge"),
            ("8. August", "Runde um den See, abends Abschiedsessen", "tasse")]:
        z += ["[[station]]", f"name = {s(name)}", f"text = {s(text)}", f"symbol = {s(symbol)}", ""]

    z += ["[karte]", "anzeigen = true", 'art = "route"', "zoom = 0", f"kacheln = {s(kacheln)}",
          'quelle = "Synthetische Testkacheln"', ""]
    for text, datum, p in [
            ("Ferienwohnung", "2026-08-03", fw),
            ("Berghütte", "2026-08-04", touren["tag1"][-1]),
            ("Alpe", "2026-08-05", touren["tag2"][-1]),
            ("Talstation", "2026-08-06", touren["tag3"][-1]),
            ("Hausberg", "2026-08-07", touren["gipfel"][-1]),
            ("See", "2026-08-08", touren["see"][len(touren["see"]) // 2])]:
        z += ["[[wegpunkt]]", f"text = {s(text)}", f"datum = {datum}", koord(p), ""]

    def wanderung(titel_, etappen, halte=(), fotos_=()):
        # eigene_kennzahlen: Die GPX-Dateien kommen nicht von Bergfex, so baut das Album ohne Hinweis.
        z.extend(["[[wanderung]]", f"titel = {s(titel_)}", "eigene_kennzahlen = true", f"kacheln = {s(kacheln)}",
                  'quelle = "Synthetische Testkacheln"', ""])
        for gpx_, et, datum, von, bis in etappen:
            z.extend(["[[wanderung.etappe]]", f"gpx = {s(gpx_)}", f"titel = {s(et)}", f"datum = {datum}",
                      f"von = {s(von)}", f"bis = {s(bis)}", ""])
        for h in halte:
            z.extend(["[[wanderung.halt]]"] + [f"{k} = {s(v) if isinstance(v, str) else v}" for k, v in h.items()] + [""])
        for etappe, (bild, km) in fotos_:
            z.extend(["[[wanderung.foto]]", f"bild = {s(bild)}", f"etappe = {etappe}", f"km = {km}", ""])

    wanderung("Dreitagestour über den Grat",
              [("tag1.gpx", "Tag 1", "2026-08-04", "Parkplatz", "Berghütte"),
               ("tag2.gpx", "Tag 2", "2026-08-05", "Berghütte", "Alpe"),
               ("tag3.gpx", "Tag 3", "2026-08-06", "Alpe", "Talstation")],
              [{"etappe": 1, "km": 2.7, "titel": "Rast", "text": "Brotzeit mit Blick ins Tal", "symbol": "tasse"},
               {"etappe": 2, "km": 3.0, "titel": "Grat", "text": "Höchster Punkt der Tour", "symbol": "berg"}],
              [(int(n[-1]), f) for n in ("tag1", "tag2", "tag3") for f in tourfotos[n]])
    wanderung("Auf den Hausberg", [("gipfel.gpx", "Hausberg", "2026-08-07", "Ferienwohnung", "Gipfel")],
              [{"etappe": 1, "km": 1.5, "titel": "Quelle", "text": "Wasser auffüllen", "symbol": "punkt"}],
              [(1, f) for f in tourfotos["gipfel"]])
    wanderung("Runde um den See", [("see.gpx", "Seerunde", "2026-08-08", "Badeplatz", "Badeplatz")],
              [{"etappe": 1, "km": 4.0, "titel": "Kiosk", "text": "Eis am Nordufer", "symbol": "tasse"}],
              [(1, f) for f in tourfotos["see"]])

    pfad = ordner / "album.toml"
    pfad.write_text("\n".join(z), encoding="utf-8")
    return pfad


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(erzeugen(Path(sys.argv[1]), sys.argv[2]))


if __name__ == "__main__":
    main()
