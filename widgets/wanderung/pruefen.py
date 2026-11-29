#!/usr/bin/env python3
"""Prüfungen für die Wanderung: Aufbereitung in fotoalbum.py und, falls vorhanden, das Widget im Browser.

Aufruf:  python widgets/wanderung/pruefen.py [--ohne-browser]

Teil 1 (immer, nur Python): Kennzahlen der Bergfex-Referenztour (WANDERUNG.md 4.3), GPX-Sonderfälle (4.1),
Halt per lat/lon (3.1), alle Fehlerfälle aus 3.2 und eine Etappe ohne Strecke; dazu `init` (3.3, 3.4) und der Bau
eines Albums mit Wanderungen (5, 12) gegen einen lokalen Kachelserver.
Teil 2 (wenn `node` und Playwright da sind): das Widget im Browser mit Fällen, die früher Fehler hatten:
Start in einem versteckten Abschnitt, Etappe ohne Strecke, mehrere Mausrad-Ereignisse, Klick auf die Karte
schließt das Foto-Fenster, Profil bei Etappen ohne Höhe. Fehlt Playwright, wird Teil 2 übersprungen.

Teil 2 außerdem im gebauten Album: Vorschau aus dem Raster in der Tour, Großansicht aus der Tour mit Datum und Name.

Ende mit Exit-Code 1, sobald eine Prüfung fehlschlägt. Es geht nichts ins Internet.
"""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "gemeinsam"))
sys.path.insert(0, str(HIER / "testdaten"))
import testseite as ts_gemeinsam  # noqa: E402  (widgets/gemeinsam/testseite.py)
import erzeugen  # noqa: E402

fa = ts_gemeinsam.fa
REPO = HIER.parent.parent


def testseite_wanderung():
    """widgets/wanderung/testseite.py (Kachelserver); per Pfad laden, "testseite" ist schon das gemeinsame Modul."""
    spec = importlib.util.spec_from_file_location("testseite_wanderung", HIER / "testseite.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul
fehlgeschlagen = []


def pruefe(name: str, ok: bool, info: str = "") -> None:
    print(f"  {'✔' if ok else '✘'} {name}" + (f"  ({info})" if info and not ok else ""))
    if not ok:
        fehlgeschlagen.append(name)


def still(f, *a, **k):
    """Ruft f auf, ohne dessen Hinweise auszugeben; gibt (Ergebnis, Fehlermeldung oder None) zurück."""
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            return f(*a, **k), None
        except SystemExit as e:
            return None, str(e)


# ── Teil 1: Aufbereitung ──

def teil_python(ordner: Path) -> dict:
    print("Aufbereitung (fotoalbum.py)")
    gpx = erzeugen.gpx_schreiben(ordner)
    shutil.copyfile(erzeugen.BERGFEX, ordner / erzeugen.BERGFEX.name)
    fotos = {"a.jpg": {"vorschau": "v", "gross": "g", "breite": 3, "hoehe": 2},
             "p.jpg": {"vorschau": "v", "gross": "g", "breite": 9, "hoehe": 2, "panorama": True}}

    def daten(w):
        """JSON-Ausschnitt (ohne Kacheln) und Fehlermeldung."""
        r, f = still(fa.wanderung_daten, {"titel": "T", "grundkarte": False, **w}, ordner, fotos)
        return (r[0] if r else None), f

    # Kennzahlen der Bergfex-Tour (4.3)
    d, f = daten({"etappe": [{"gpx": erzeugen.BERGFEX.name}]})
    pruefe("Bergfex-Kennzahlen aus den Bergfex-Angaben",
           f is None and d["kennzahlen"] == {"strecke": 8051, "aufstieg": 123, "abstieg": 127, "hoechster": 901,
                                             "dauer": 9896}, f or str(d and d["kennzahlen"]))
    d, f = daten({"eigene_kennzahlen": True, "etappe": [{"gpx": erzeugen.BERGFEX.name}]})
    pruefe("Bergfex-Kennzahlen selbst berechnet",
           f is None and d["kennzahlen"] == {"strecke": 8042, "aufstieg": 123, "abstieg": 127, "hoechster": 901,
                                             "dauer": 9896}, f or str(d and d["kennzahlen"]))
    pruefe("Route vereinfacht (höchstens etwa 1500 Punkte, Abstand mindestens 10 m)",
           d is not None and 100 < len(d["etappen"][0]["m"]) <= 1501
           and min(b - a for a, b in zip(d["etappen"][0]["m"], d["etappen"][0]["m"][1:])) >= 9)

    # GPX-Sonderfälle (4.1)
    g = still(fa.gpx_lesen, gpx["zwei-spuren"])[0]
    pruefe("zwei Spuren: nur die erste", g["anzahl_spuren"] == 2 and g["name"] == "Erste Spur")
    d, f = daten({"etappe": [{"gpx": "zwei-stuecke.gpx"}]})
    pruefe("zwei Stücke: eine Lücke", f is None and len(d["etappen"][0].get("luecken", [])) == 1, f or "")
    g = still(fa.gpx_lesen, gpx["nur-rte"])[0]
    pruefe("nur Route: gelesen, Name aus metadata", g["name"] == "Geplante Route" and len(g["stuecke"][0]) > 10)
    d, f = daten({"etappe": [{"gpx": "ohne-hoehe-zeit.gpx"}]})
    pruefe("ohne Höhe und Zeit: nur die Strecke, kein Höhenprofil",
           f is None and set(d["etappen"][0]["kennzahlen"]) == {"strecke"} and "h" not in d["etappen"][0], f or "")
    pruefe("Höhen ergänzen (_auffuellen)",
           fa._auffuellen([None, 10.0, None, 30.0, None], [0, 1, 2, 3, 4]) == [10.0, 10.0, 20.0, 30.0, 30.0]
           and fa._auffuellen([None, None], [0, 1]) is None)

    # Halt per lat/lon (3.1): ein Punkt der Route, etwas daneben, landet an derselben Stelle
    d, _ = daten({"etappe": [{"gpx": "tag1.gpx"}]})
    i = len(d["etappen"][0]["m"]) // 2
    g = still(fa.gpx_lesen, gpx["tag1"])[0]
    et = fa.etappe_aufbereiten(g, False)
    lat, lon = et["punkte"][i][1] + 0.0002, et["punkte"][i][2]
    d2, f = daten({"etappe": [{"gpx": "tag1.gpx"}], "halt": [{"lat": lat, "lon": lon, "titel": "x"}]})
    m = d2 and [e["m"] for e in d2["eintraege"] if e.get("titel") == "x"][0]
    pruefe("Halt per lat/lon: Position auf der Route", f is None and abs(m - et["punkte"][i][0]) < 40, f or str(m))

    # Fehlerfälle (3.2); jeder muss mit einer Meldung abbrechen, die den Text enthält
    zwei = {"etappe": [{"gpx": "tag1.gpx"}, {"gpx": "tag2.gpx"}]}
    (ordner / "punkt.gpx").write_text('<?xml version="1.0"?><gpx xmlns="http://www.topografix.com/GPX/1/1"><trk>'
                                      '<trkseg><trkpt lat="47.4" lon="11.0"/><trkpt lat="47.4" lon="11.0"/></trkseg>'
                                      "</trk></gpx>", encoding="utf-8")
    (ordner / "leer.gpx").write_text('<?xml version="1.0"?><gpx xmlns="http://www.topografix.com/GPX/1/1"/>',
                                     encoding="utf-8")
    faelle = [
        ("unbekannter Schlüssel", {**zwei, "gpx": "x.gpx"}, "unbekannter Schlüssel gpx"),
        ("unbekannter Schlüssel an Etappe", {"etappe": [{"gpx": "tag1.gpx", "farbe": 1}]}, "unbekannter Schlüssel farbe"),
        ("unbekannter Schlüssel an Halt", {**zwei, "halt": [{"km": 1, "titel": "x", "farbe": 1}]}, "unbekannter Schlüssel farbe"),
        ("unbekannter Schlüssel an Foto", {**zwei, "foto": [{"bild": "a.jpg", "etappe": 1, "km": 1, "x": 1}]}, "unbekannter Schlüssel x"),
        ("Zoomstufen", {**zwei, "zoom_stufen": [0, 3, 2]}, "zoom_stufen"),
        ("Kachelqualität", {**zwei, "kachel_qualitaet": 20}, "kachel_qualitaet"),
        ("GPX fehlt", {"etappe": [{"gpx": "nix.gpx"}]}, "nicht gefunden"),
        ("GPX leer", {"etappe": [{"gpx": "leer.gpx"}]}, "keine Punkte"),
        ("Etappe ohne Strecke", {"etappe": [{"gpx": "punkt.gpx"}]}, "keine Strecke"),
        ("unbekanntes Symbol", {**zwei, "halt": [{"km": 1, "titel": "x", "symbol": "zelt"}]}, "unbekanntes Symbol"),
        ("km jenseits der Etappe", {**zwei, "halt": [{"etappe": 1, "km": 99, "titel": "x"}]}, "liegt nicht auf"),
        ("km und lat/lon", {**zwei, "halt": [{"km": 1, "lat": 47.4, "lon": 11.0, "titel": "x"}]}, "nicht beides"),
        ("weder km noch lat/lon", {**zwei, "halt": [{"titel": "x"}]}, "Position fehlt"),
        ("nur lat", {**zwei, "halt": [{"lat": 47.4, "titel": "x"}]}, "gehören zusammen"),
        ("Halt zu weit weg", {**zwei, "halt": [{"lat": 47.0, "lon": 11.0, "titel": "x"}]}, "höchstens 200 m"),
        ("Halt ohne Titel und Text", {**zwei, "halt": [{"km": 1}]}, "'titel' oder 'text'"),
        ("Foto ohne Etappe (mehrtägig)", {**zwei, "foto": [{"bild": "a.jpg", "km": 1}]}, "braucht jedes Foto 'etappe'"),
        ("Bild unbekannt", {**zwei, "foto": [{"bild": "b.jpg", "etappe": 1, "km": 1}]}, "kein [[bild]]"),
        ("Panorama", {**zwei, "foto": [{"bild": "p.jpg", "etappe": 1, "km": 1}]}, "Panorama"),
        ("Bild doppelt", {**zwei, "foto": [{"bild": "a.jpg", "etappe": 1, "km": 1},
                                           {"bild": "a.jpg", "etappe": 2, "km": 1}]}, "zweimal"),
        ("keine Etappe", {"etappe": []}, "mindestens eine"),
    ]
    for name, w, text in faelle:
        _, f = daten(w)
        pruefe(f"Fehler: {name}", f is not None and text in f, f or "kein Abbruch")
    return gpx


# ── Teil 1b: init und Bau (WANDERUNG.md 3.3, 3.4, 5, 12) ──

def album_ordner(ordner: Path) -> Path:
    """Ordner mit der Dreitagestour, einer Runde ohne Zeit, zwei Rundtouren an aufeinanderfolgenden Tagen und Fotos."""
    o = ordner / "album"
    erzeugen.gpx_schreiben(o)
    for n in ("zwei-stuecke", "zwei-spuren", "nur-rte"):
        (o / f"{n}.gpx").unlink()
    runde = erzeugen.runde_punkte()
    for name, tag in (("runde-a", 1), ("runde-b", 2)):   # gleiche Runde (3 km nördlich) an zwei Tagen: zwei Wanderungen
        t0 = dt.datetime(2026, 9, tag, 8, 0, tzinfo=dt.timezone.utc)
        pkt = "".join(erzeugen._trkpt("trkpt", (la + 0.03, lo, 500.0, t0 + dt.timedelta(seconds=20 * i)))
                      for i, (la, lo) in enumerate(runde))
        (o / f"{name}.gpx").write_text(erzeugen._gpx(f"<trk><name>{name}</name><trkseg>{pkt}</trkseg></trk>"),
                                       encoding="utf-8")
    t1, t2, t3 = (erzeugen.tour_punkte(n) for n in ("tag1", "tag2", "tag3"))
    erzeugen.foto(o, 1, t1[200][:2], t1[200][3])
    erzeugen.foto(o, 2, (t2[300][0] + 0.0005, t2[300][1]), t2[300][3])     # etwa 55 m neben der Route
    erzeugen.foto(o, 3, (t3[100][0] + 0.01, t3[100][1]), t3[100][3])       # etwa 1 km weg: gehört zu keiner Tour
    erzeugen.foto(o, 4)                                                    # ohne GPS
    erzeugen.foto(o, 5, t3[400][:2], t3[400][3])
    erzeugen.foto(o, 6, runde[60], dt.datetime(2026, 7, 1, 12, 0))         # an der Runde ohne Zeitangaben
    return o


def bauen(o: Path, kacheln: str, toml: str, ausgabe: str = "album.html") -> subprocess.CompletedProcess:
    (o / "album.toml").write_text(toml, encoding="utf-8")
    return subprocess.run([sys.executable, str(REPO / "fotoalbum.py"), "build", str(o), "-o", str(o / ausgabe)],
                          capture_output=True, text=True, env={**os.environ, "HOME": str(o)})  # Kacheln nicht cachen


def teil_bau(ordner: Path) -> Path | None:
    print("init und Bau (fotoalbum.py)")
    import tomllib
    o = album_ordner(ordner)
    lauf = subprocess.run([sys.executable, str(REPO / "fotoalbum.py"), "init", str(o)], capture_output=True, text=True)
    pruefe("init läuft", lauf.returncode == 0, lauf.stderr)
    if lauf.returncode:
        return None
    text = (o / "album.toml").read_text(encoding="utf-8")
    cfg = tomllib.loads(text)
    ws = cfg.get("wanderung", [])
    pruefe("init: vier Wanderungen (Dreitagestour, Runde ohne Zeit, zwei Rundtouren getrennt)",
           [[e["gpx"] for e in w["etappe"]] for w in ws]
           == [["tag1.gpx", "tag2.gpx", "tag3.gpx"], ["runde-a.gpx"], ["runde-b.gpx"], ["ohne-hoehe-zeit.gpx"]],
           str([[e["gpx"] for e in w["etappe"]] for w in ws]))
    if len(ws) != 4:
        return None
    pruefe("init: Titel aus der GPX-Datei, Etappen Tag n mit Datum",
           ws[0]["titel"] == "Parkplatz – Berghütte" and [e["titel"] for e in ws[0]["etappe"]] == ["Tag 1", "Tag 2", "Tag 3"]
           and [e.get("datum") for e in ws[0]["etappe"]] == [dt.date(2026, 8, 4), dt.date(2026, 8, 5), dt.date(2026, 8, 6)],
           str(ws[0]))
    fotos = [(f["bild"], f["etappe"]) for f in ws[0].get("foto", [])]
    pruefe("init: Fotos bis 200 m an der Route, nach Etappe sortiert; weit weg und ohne GPS fehlen",
           fotos == [("foto-1.jpg", 1), ("foto-2.jpg", 2), ("foto-5.jpg", 3)]
           and all("foto-3.jpg" != f["bild"] and "foto-4.jpg" != f["bild"] for w in ws for f in w.get("foto", [])),
           str(fotos))
    et = fa.etappe_aufbereiten(still(fa.gpx_lesen, o / "tag1.gpx")[0], False)
    m = fa.naechster_routenpunkt([et], *erzeugen.tour_punkte("tag1")[200][:2])[1]
    pruefe("init: km auf 0,1 km gerundet", ws[0]["foto"][0]["km"] == round(m / 1000, 1), f"{ws[0]['foto'][0]['km']} / {m}")
    pruefe("init: Datum einer Etappe ohne Zeit aus dem Foto, mit Kommentar",
           ws[3]["etappe"][0].get("datum") == dt.date(2026, 7, 1)
           and "datum = 2026-07-01   # aus Foto foto-6.jpg, nicht aus der GPX-Datei" in text, str(ws[3]))
    pruefe("init: Kachel-Schätzung als Kommentar und in der Ausgabe",
           text.count("# Karte: etwa ") == 4 and "Kacheln, etwa" in lauf.stdout, lauf.stdout)

    ts_wanderung = testseite_wanderung()
    with ts_wanderung.Kachelserver() as server:
        lokal = text.replace("[karte]\n", f"[karte]\nkacheln = {fa.toml_str(server.vorlage)}\n").replace(
            f"# kacheln = {fa.toml_str(fa.WANDERUNG_DEFAULTS['kacheln'])}", f"kacheln = {fa.toml_str(server.vorlage)}")
        nur_tag = lokal[:lokal.index("[[wanderung]]", lokal.index("tag3.gpx"))]   # nur die Dreitagestour
        galerie = '\n[galerie]\nbilder = ["foto-1.jpg", "foto-3.jpg", "foto-5.jpg"]\n'
        lauf = bauen(o, kacheln=server.vorlage, toml=nur_tag + galerie)
        pruefe("Bau mit Wanderung und [galerie] läuft", lauf.returncode == 0, lauf.stderr[-400:])
        if lauf.returncode:
            return None
        h = (o / "album.html").read_text(encoding="utf-8")
        daten = json.loads(re.search(r'id="album-daten">(.*?)</script>', h).group(1).replace("<\\/", "</"))["widgets"]
        w = daten.get("wanderung-1", {})
        pos = [h.find(x) for x in ('<album-karte', '<album-wanderung data-daten="wanderung-1"', "<album-raster")]
        pruefe("Bau: Abschnitt mit dem Titel als Pille zwischen Karte und Raster",
               -1 not in pos and pos == sorted(pos)
               and '<album-abschnitt titel="Parkplatz – Berghütte"><album-wanderung' in h, str(pos))
        tf = [e for e in w.get("eintraege", []) if e["art"] == "foto"]
        pruefe("Bau: Tour-Fotos verweisen auf die Bilder des Rasters, das Foto außerhalb der Galerie bekommt k = 4",
               [(e["vorschau"], e["gross"]) for e in tf]
               == [("vorschau-1", "voll-1"), ("vorschau-4", "voll-4"), ("vorschau-3", "voll-3")], str(tf))
        pruefe("Bau: Foto außerhalb der Galerie als <script>-Blöcke, jedes Bild genau einmal",
               all(h.count(f'id="{x}-{k}"') == 1 for x in ("vorschau", "voll") for k in (1, 2, 3, 4))
               and '<script type="application/octet-stream" data-typ="image/jpeg" id="vorschau-4">' in h
               and 'id="foto-4"' not in h and 'id="vorschau-5"' not in h, "")
        pruefe("Bau: Maße, Datum und Name der Tour-Fotos",
               all(e["breite"] > 0 and e["hoehe"] > 0 for e in tf)
               and [(e.get("name"), e.get("datum")) for e in tf] == [("foto-1.jpg", "2026-08-04"),
                                                                    ("foto-2.jpg", "2026-08-05"),
                                                                    ("foto-5.jpg", "2026-08-06")], str(tf))
        pruefe("Bau: Kacheln eingebettet und genannt",
               len(w.get("kacheln", [])) > 0 and all(h.count(f'id="{k[3]}"') == 1 for k in w["kacheln"])
               and "Parkplatz – Berghütte': " in lauf.stdout and " Kacheln, " in lauf.stdout, lauf.stdout)
        pruefe("Bau: Hinweis ohne JavaScript nennt die Wanderung, Bild ohne Verweis gemeldet",
               "es fehlen aber die Karte und die Wanderung." in h
               and re.search(r"Hinweis: 2 Bilder stehen weder in \[galerie\] noch in einer Wanderung und werden nicht "
                             r"eingebettet: .*foto-4\.jpg", lauf.stdout) is not None,
               lauf.stdout)
        lauf = bauen(o, server.vorlage, lokal, "alle.html")
        h2 = (o / "alle.html").read_text(encoding="utf-8") if lauf.returncode == 0 else ""
        pruefe("Bau: mehrere Wanderungen, je ein Abschnitt in der Reihenfolge der album.toml",
               lauf.returncode == 0 and re.findall(r'<album-wanderung data-daten="([^"]+)"', h2)
               == [f"wanderung-{n}" for n in (1, 2, 3, 4)] and "die Wanderungen." in h2, lauf.stderr[-300:])
        ohne = text[:text.index("# ── Wanderungen")].replace("anzeigen = true", "anzeigen = false")
        lauf = bauen(o, server.vorlage, ohne, "ohne.html")
        h3 = (o / "ohne.html").read_text(encoding="utf-8") if lauf.returncode == 0 else ""
        pruefe("Bau ohne [[wanderung]]: kein Widget, kein Code der Wanderung",
               lauf.returncode == 0 and "<album-wanderung" not in h3 and 'get("album-wanderung")' not in h3,
               lauf.stderr[-300:])
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        block = re.search(r"^\[\[wanderung\]\].*?(?=^```)", readme, flags=re.S | re.M).group(0)
        block = block.replace('bild = "IMG_0001.HEIC"', 'bild = "foto-1.jpg"').replace(
            "# kacheln = ", f"kacheln = {fa.toml_str(server.vorlage)}\n# ", 1)
        lauf = bauen(o, server.vorlage, ohne + "\n" + block, "readme.html")
        pruefe("README-Beispiel der Wanderung baut", lauf.returncode == 0, lauf.stderr[-300:])
        for name, toml, meldung in [
            ("[wanderung] statt [[wanderung]]", ohne + '\n[wanderung]\ntitel = "x"\n', "doppelten Klammern"),
            ("Verweis auf ein unbekanntes Bild", nur_tag.replace('bild = "foto-2.jpg"', 'bild = "foto-9.jpg"'),
             "kein [[bild]]"),
            ("Bild doppelt in [[bild]]", nur_tag + '\n[[bild]]\ndatei = "foto-2.jpg"\n', "mehrfach als 'datei'"),
        ]:
            lauf = bauen(o, server.vorlage, toml, "fehler.html")
            pruefe(f"Bau-Fehler: {name}", lauf.returncode != 0 and meldung in lauf.stderr, lauf.stderr[-300:] or "kein Abbruch")
    return o / "album.html"


ALBUM_JS = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1200,height:900}});
 const fehler=[];p.on('pageerror',e=>fehler.push(e.message));
 await p.goto('file://'+process.argv[2]);await p.waitForTimeout(600);
 await p.evaluate(()=>{document.addEventListener('album-grossansicht',e=>{window.__d=e.detail},true);
   document.querySelector('album-wanderung').scrollIntoView()});
 await p.waitForTimeout(500);
 const vorher=await p.evaluate(()=>{const r=document.querySelector('album-wanderung').shadowRoot,i=r.querySelector('.detail img');
   return {src:i?i.src.slice(0,22):"",lazyGeladen:!!document.getElementById('vorschau-3').currentSrc}});
 await p.evaluate(()=>document.querySelector('album-wanderung').shadowRoot.querySelector('.detail .pp').click());
 await p.waitForTimeout(600);
 const g=await p.evaluate(()=>({offen:document.querySelector('album-grossansicht').hasAttribute('offen'),d:window.__d}));
 console.log(JSON.stringify({vorher,g,fehler}));await b.close()})();
"""


def teil_album(album: Path) -> None:
    print("Album mit Wanderung im Browser (Playwright)")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        print("  – übersprungen: node mit Playwright nicht gefunden")
        return
    js = album.parent / "pruefen_album.js"
    js.write_text(ALBUM_JS, encoding="utf-8")
    lauf = subprocess.run([node, str(js), str(album)], capture_output=True, text=True, timeout=120)
    try:
        x = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        pruefe("Browser-Lauf (Album)", False, (lauf.stderr or lauf.stdout)[-400:])
        return
    pruefe("Album: keine JavaScript-Fehler", not x["fehler"], "; ".join(x["fehler"]))
    pruefe("Album: Detail zeigt die Vorschau aus dem Raster, auch bevor das Rasterbild geladen ist",
           x["vorher"]["src"].startswith("data:image/jpeg"), str(x["vorher"]))
    d = x["g"]["d"] or {}
    pruefe("Album: Großansicht aus der Tour mit den Fotos der Tour, Datum und Name",
           x["g"]["offen"] and [b.get("bild") for b in d.get("bilder", [])] == ["voll-1", "voll-4", "voll-3"]
           and d["bilder"][0].get("name") == "foto-1.jpg" and d["bilder"][0].get("datum") == "2026-08-04", str(x["g"]))


# ── Teil 2: Widget im Browser ──

BROWSER_JS = r"""
const {chromium}=require('playwright');
const ordner=process.argv[2],erg={};
const W='album-wanderung';
function zustand(p){return p.evaluate(()=>{const r=document.querySelector('album-wanderung').shadowRoot;
  const g=r.querySelector('.rg');return {kacheln:[...r.querySelectorAll('.kacheln img')].filter(i=>i.style.display!=='none').length,
  skala:g?+((g.getAttribute('transform')||'').match(/scale\(([^)]+)\)/)||[0,0])[1]:0,
  plus:r.querySelector('.plus').disabled,minus:r.querySelector('.minus').disabled,
  fenster:r.querySelector('.fenster').classList.contains('an'),profil:!!r.querySelector('.psvg polyline'),
  aktiv:document.querySelector('album-wanderung').hasAttribute('aktiv')}})}
async function seite(b,datei,breite){const p=await b.newPage({viewport:{width:breite||1200,height:900}});
  const fehler=[];p.on('pageerror',e=>fehler.push(e.message));p.fehler=fehler;
  await p.goto('file://'+ordner+'/'+datei);await p.waitForTimeout(400);return p}
async function mitFrist(name,ms,f){
  try{erg[name]=await Promise.race([f(),new Promise((_,n)=>setTimeout(()=>n(new Error('Zeitüberschreitung (hängt die Seite?)')),ms))])}
  catch(e){erg[name]={fehler:String(e.message||e)}}}
(async()=>{const b=await chromium.launch();
 await mitFrist('versteckt',20000,async()=>{
   const p=await seite(b,'versteckt.html');const vorher=await zustand(p);
   await p.evaluate(()=>document.getElementById('weg').remove());await p.waitForTimeout(600);
   return {vorher,nachher:await zustand(p),fehler:p.fehler}});
 await mitFrist('strecke0',15000,async()=>{const p=await seite(b,'strecke0.html');return {z:await zustand(p),fehler:p.fehler}});
 await mitFrist('rad',20000,async()=>{
   const p=await seite(b,'normal.html');const k=p.locator(W).locator('.karte');await k.scrollIntoViewIfNeeded();
   await p.locator(W).locator('.plus').click();await p.waitForTimeout(400);const nachPlus=await zustand(p);
   const r=await k.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);await p.keyboard.down('Control');
   for(let i=0;i<6;i++){await p.mouse.wheel(0,40);await p.waitForTimeout(15)}
   await p.keyboard.up('Control');await p.waitForTimeout(500);return {nachPlus,nachRad:await zustand(p),fehler:p.fehler}});
 await mitFrist('fenster',20000,async()=>{
   const p=await seite(b,'normal.html');await p.locator(W).locator('.karte').scrollIntoViewIfNeeded();
   await p.locator(W).locator('.marken .mk[aria-label^="Foto"]').last().click();await p.waitForTimeout(300);const offen=await zustand(p);
   const r=await p.locator(W).locator('.karte').boundingBox();await p.mouse.click(r.x+8,r.y+r.height-30);await p.waitForTimeout(300);
   return {offen:offen.fenster,danach:(await zustand(p)).fenster,fehler:p.fehler}});
 await mitFrist('hoehe',15000,async()=>{
   const p=await seite(b,'hoehe.html');const gesamt=await zustand(p);
   await p.locator(W).locator('.schalter button').nth(2).click();await p.waitForTimeout(300);
   return {gesamt:gesamt.profil,tag2:(await zustand(p)).profil,fehler:p.fehler}});
 console.log(JSON.stringify(erg));await b.close();process.exit(0)})();
"""


def teil_browser(ordner: Path, gpx: dict) -> None:
    print("Widget im Browser (Playwright)")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        print("  – übersprungen: node mit Playwright nicht gefunden")
        return
    ts_wanderung = testseite_wanderung()

    fotos, bloecke = {}, []
    b = fa.bild_verarbeiten(erzeugen.foto(ordner, 1), dict(fa.DEFAULTS))
    fotos["foto-1.jpg"] = {"vorschau": "wfoto-1", "gross": "wgross-1", "breite": b["w"], "hoehe": b["h"]}
    bloecke += [fa.eingebettet("wfoto-1", b["klein"]), fa.eingebettet("wgross-1", b["gross"])]

    with ts_wanderung.Kachelserver() as server:
        w = {"titel": "Prüfung", "kacheln": server.vorlage, "etappe": [{"gpx": "tag2.gpx", "von": "Hütte"}],
             "foto": [{"bild": "foto-1.jpg", "km": 3.0}]}
        normal, kachelbloecke = still(fa.wanderung_daten, w, ordner, fotos, 1, zwischenspeicher=False)[0]
        mehr = {"titel": "Höhe", "grundkarte": False, "etappe": [{"gpx": "ohne-hoehe-zeit.gpx"}, {"gpx": "tag2.gpx"}]}
        hoehe = still(fa.wanderung_daten, mehr, ordner, fotos)[0][0]
    alle = bloecke + [fa.eingebettet(k, v) for k, v in kachelbloecke]
    # Etappe ohne Strecke: Python lehnt sie ab, das Widget muss trotzdem nicht hängen
    null = copy.deepcopy(normal)
    e = null["etappen"][0]
    for k in ("x", "y", "m", "h", "s"):
        e[k] = e[k][:1]
    e.pop("luecken", None)
    e["laenge"], null["eintraege"], null["kacheln"] = 0, [], []

    def schreiben(datei, daten, kopf=""):
        inhalt = '<section style="grid-column:1/-1"><album-wanderung data-daten="w"></album-wanderung></section>'
        seite = ts_gemeinsam.fallseite("Prüfung", inhalt, {"w": daten}, alle, ["wanderung"], "light")
        (ordner / datei).write_text(seite.replace("<title>", kopf + "<title>", 1), encoding="utf-8")

    schreiben("normal.html", normal)
    schreiben("versteckt.html", normal, '<style id="weg">main{display:none!important}</style>')
    schreiben("strecke0.html", null)
    schreiben("hoehe.html", hoehe)
    js = ordner / "pruefen_browser.js"
    js.write_text(BROWSER_JS, encoding="utf-8")
    lauf = subprocess.run([node, str(js), str(ordner)], capture_output=True, text=True, timeout=180)
    try:
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        pruefe("Browser-Lauf", False, (lauf.stderr or lauf.stdout)[-400:])
        return

    def teil(name):
        x = erg.get(name, {})
        if "fehler" in x and isinstance(x["fehler"], str):
            pruefe(name, False, x["fehler"])
            return None
        if x.get("fehler"):
            pruefe(f"{name}: keine JavaScript-Fehler", False, "; ".join(x["fehler"]))
        return x

    x = teil("versteckt")
    if x:
        pruefe("versteckt gestartet: rechnet nichts, solange die Karte keine Größe hat", x["vorher"]["kacheln"] == 0)
        z0 = normal["ansichten"][0]["stufen"]["desktop"][0]
        pruefe("versteckt gestartet: nach dem Aufklappen Stufe 0 mit Kacheln",
               x["nachher"]["kacheln"] > 0 and abs(x["nachher"]["skala"] - 2.0 ** (z0 - 18)) < 1e-6
               and x["nachher"]["minus"], str(x["nachher"]))
    x = teil("strecke0")
    if x:
        pruefe("Etappe ohne Strecke: Widget läuft, Seite hängt nicht", x["z"]["aktiv"])
    x = teil("rad")
    if x:
        pruefe("Mausrad: mehrere Ereignisse heraus = eine Stufe heraus",
               not x["nachPlus"]["minus"] and x["nachRad"]["minus"] and not x["nachRad"]["plus"], str(x))
    x = teil("fenster")
    if x:
        pruefe("Klick auf die Karte schließt das Foto-Fenster", x["offen"] and not x["danach"], str(x))
    x = teil("hoehe")
    if x:
        pruefe("Etappe ohne Höhe: kein Profil in „Gesamt“, Profil am Tag mit Höhen", not x["gesamt"] and x["tag2"],
               str(x))


def main() -> None:
    if any(a not in ("--ohne-browser",) for a in sys.argv[1:]):
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        gpx = teil_python(ordner)
        album = teil_bau(ordner)
        if "--ohne-browser" not in sys.argv:
            teil_browser(ordner, gpx)
            if album:
                teil_album(album)
    if fehlgeschlagen:
        print(f"\n{len(fehlgeschlagen)} Prüfung(en) fehlgeschlagen.")
        sys.exit(1)
    print("\nAlle Prüfungen bestanden.")


if __name__ == "__main__":
    main()
