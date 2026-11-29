#!/usr/bin/env python3
"""Prüfungen für die Karte: Aufbereitung und Bau in fotoalbum.py und, falls vorhanden, das Widget im Browser.

Aufruf:  python widgets/karte/pruefen.py [--ohne-browser]

Teil 1 (immer, nur Python): Datenformat (KARTE.md 4.1) an den Testfällen aus testdaten/faelle.toml, alle
Fehlerfälle (3.2), Bau eines Albums mit und ohne Karte (Abschnitt, Kartenbild, Daten, Hinweis ohne JavaScript),
das Beispiel aus README.md. Die Kacheln liefert der lokale Kachelserver der Wanderung.
Teil 2 (wenn `node` da ist): Datumsformate von Python (datum_text, zeitraum_text) gegen format.js.
Teil 3 (wenn `node` mit Playwright da ist): das gebaute Album im Browser: Marken und Liste, Klick auf eine Marke,
Karte ohne Liste, Startzustand des Abschnitts, ohne JavaScript weder Pille noch Abstand, dafür der Hinweis.

Ende mit Exit-Code 1, sobald eine Prüfung fehlschlägt. Es geht nichts ins Internet.
"""
from __future__ import annotations

import contextlib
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
import tomllib
from pathlib import Path

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[1]
sys.path.insert(0, str(REPO))
import fotoalbum as fa  # noqa: E402

fehlgeschlagen = []


def pruefe(name: str, ok: bool, info: str = "") -> None:
    print(f"  {'✔' if ok else '✘'} {name}" + (f"  ({info})" if info and not ok else ""))
    if not ok:
        fehlgeschlagen.append(name)


def still(f, *a, **k):
    """Ruft f auf, ohne dessen Ausgaben; gibt (Ergebnis, Fehlermeldung oder None, Ausgabe) zurück."""
    aus = io.StringIO()
    with contextlib.redirect_stdout(aus):
        try:
            return f(*a, **k), None, aus.getvalue()
        except SystemExit as e:
            return None, str(e), aus.getvalue()


def kachelserver():
    spec = importlib.util.spec_from_file_location("wanderung_testseite", REPO / "widgets" / "wanderung" / "testseite.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul.Kachelserver()


def toml_wert(v) -> str:
    if isinstance(v, (dt.date, bool)):
        return v.isoformat() if isinstance(v, dt.date) else str(v).lower()
    return fa.toml_str(v) if isinstance(v, str) else str(v)


def album(ordner: Path, toml: str) -> str:
    """Baut ein kleines Album in ordner und liefert das HTML (oder 'FEHLER: …')."""
    from PIL import Image
    ordner.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (900, 600), (86, 150, 214)).save(ordner / "foto.jpg", quality=80)
    (ordner / "album.toml").write_text('titel = "Prüfung"\n\n[[bild]]\ndatei = "foto.jpg"\n\n' + toml, encoding="utf-8")
    lauf = subprocess.run([sys.executable, str(REPO / "fotoalbum.py"), "build", str(ordner)], capture_output=True,
                          text=True, env={**os.environ, "HOME": str(ordner)})  # Testkacheln nicht zwischenspeichern
    if lauf.returncode:
        return "FEHLER: " + lauf.stderr
    return (ordner / "album.html").read_text(encoding="utf-8")


def widgetdaten(seite: str) -> dict:
    m = re.search(r'<script type="application/json" id="album-daten">(.*?)</script>', seite, flags=re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))["widgets"] if m else {}


def karte_toml(vorlage: str, fall: dict) -> str:
    z = ["[karte]", f"kacheln = {fa.toml_str(vorlage)}"] + [f"{k} = {toml_wert(v)}" for k, v in fall.get("karte", {}).items()]
    for w in fall["wegpunkt"]:
        z += ["", "[[wegpunkt]]"] + [f"{k} = {toml_wert(v)}" for k, v in w.items()]
    return "\n".join(z) + "\n\n"


# ── Teil 1: Aufbereitung und Bau ──

def teil_python(ordner: Path, vorlage: str) -> None:
    print("Aufbereitung und Bau (fotoalbum.py)")
    with open(HIER / "testdaten" / "faelle.toml", "rb") as f:
        faelle = {x["name"]: x for x in tomllib.load(f)["fall"]}

    def daten(fall=None, karte=None, wegpunkt=None):
        cfg = {"karte": {"kacheln": vorlage, **(karte or (fall or {}).get("karte", {}))},
               "wegpunkt": wegpunkt if wegpunkt is not None else fall["wegpunkt"]}
        r, f, aus = still(fa.karte_daten, cfg, zwischenspeicher=False)
        return (r[0] if r else None), f, aus

    d, f, _ = daten(faelle["route"])
    w = d and d["wegpunkte"]
    pruefe("Datenformat (4.1): Kopf, Route, Wegpunkte",
           f is None and {k: d[k] for k in ("version", "bild", "breite", "hoehe", "quelle", "route")}
           == {"version": 1, "bild": "karte-1", "breite": fa.KARTE_W, "hoehe": fa.KARTE_H,
               "quelle": "© OpenStreetMap-Mitwirkende", "route": True} and len(w) == 4, f or str(d))
    pruefe("Datenformat: leerer Text und fehlendes Datum fehlen, Datum als ISO-Text, keine Grad",
           d is not None and w[0]["text"] == "Ankunft am Bahnhof" and w[0]["datum"] == "2026-08-04"
           and set(w[2]) == {"datum", "x", "y"} and set(w[3]) == {"text", "x", "y"}
           and all(0 <= p["x"] <= fa.KARTE_W and 0 <= p["y"] <= fa.KARTE_H and round(p["x"], 1) == p["x"] for p in w))
    pruefe("Datenformat: je Wegpunkt eine Marke an seiner Stelle",
           d is not None and [m["nr"] for m in d["marken"]] == [[1], [2], [3], [4]]
           and all((m["x"], m["y"]) == (p["x"], p["y"]) for m, p in zip(d["marken"], w)))
    d, f, _ = daten(faelle["nah"])
    pruefe("nahe Wegpunkte teilen sich eine Marke („2 · 4“)", d is not None and [m["nr"] for m in d["marken"]]
           == [[1], [2, 4], [3]], f or str(d and d["marken"]))
    d, f, aus = daten(faelle["einer"])
    pruefe("ein Wegpunkt: keine Route, Zoomstufe 12", d is not None and not d["route"] and "Zoomstufe 12" in aus, aus)
    d, f, _ = daten(faelle["punkte"])
    pruefe("art = \"punkte\": keine Route", d is not None and not d["route"])
    d, f, aus = daten(faelle["fester-zoom"])
    pruefe("zoom = 9 gilt", d is not None and "Zoomstufe 9" in aus, aus)
    d, f, _ = daten(faelle["ohne-liste"])
    pruefe("ohne Text und Datum: nur Bildpixel", d is not None and all(set(p) == {"x", "y"} for p in d["wegpunkte"]))
    pruefe("anzeigen = false: keine Karte", daten(faelle["route"], karte={"anzeigen": False})[0] is None)
    pruefe("ohne Wegpunkte: keine Karte", daten(karte={}, wegpunkt=[])[0] is None)

    gut = {"lat": 47.26, "lon": 11.39}
    fehler = [
        ("unbekannter Schlüssel in [karte]", {"karte": {"farbe": "rot"}}, "Unbekannte Einstellung in [karte]: farbe"),
        ("falscher Typ in [karte]", {"karte": {"zoom": "9"}}, "[karte] zoom: unerwarteter Wert"),
        ("art unbekannt", {"karte": {"art": "linie"}}, 'art muss "route" oder "punkte"'),
        ("zoom zu klein", {"karte": {"zoom": 1}}, "zoom muss 0 (automatisch) oder 2 bis 18"),
        ("zoom zu groß", {"karte": {"zoom": 19}}, "zoom muss 0 (automatisch) oder 2 bis 18"),
        ("lat fehlt", {"wegpunkt": [gut, {"lon": 11.39}]}, "Wegpunkt 2: 'lat' und 'lon' müssen Zahlen sein"),
        ("lat als Wahrheitswert", {"wegpunkt": [{"lat": True, "lon": 11.39}]}, "müssen Zahlen sein"),
        ("lat außerhalb", {"wegpunkt": [{"lat": 91, "lon": 11.39}]}, "außerhalb des gültigen Bereichs"),
        ("ungültiges Datum", {"wegpunkt": [{**gut, "datum": "31.02.2026"}]}, "Wegpunkt 1"),
        ("Kacheln nicht erreichbar", {"karte": {"kacheln": "http://127.0.0.1:9/{z}/{x}/{y}.png"}}, "anzeigen = false"),
    ]
    for name, teil, text in fehler:
        _, f, _ = daten(karte=teil.get("karte", {}), wegpunkt=teil.get("wegpunkt", [gut]))
        pruefe(f"Fehler: {name}", f is not None and text in f, f or "kein Abbruch")

    stationen = '[[station]]\nname = "Tag 1"\ntext = "Anreise"\n\n'
    beides = album(ordner / "beides", stationen + karte_toml(vorlage, faelle["route"]))
    w = widgetdaten(beides)
    pruefe("Album mit Stationen und Karte baut", not beides.startswith("FEHLER"), beides[:300])
    pruefe("Album mit Karte: Daten, Kartenbild als <script>-Block, Abschnitt, Component",
           w.get("karte", {}).get("bild") == "karte-1"
           and '<script type="application/octet-stream" data-typ="image/jpeg" id="karte-1">' in beides
           and '<album-abschnitt titel="Karte"><album-karte data-daten="karte"></album-karte></album-abschnitt>' in beides
           and 'customElements.define("album-karte"' in beides and beides.count('customElements.define("album-abschnitt"') == 1)
    pruefe("Hinweis ohne JavaScript nennt Stationen und Karte", "es fehlen aber die Stationen und die Karte." in beides)
    pruefe("keine alte Karte mehr im HTML (kein <img> der Karte, keine Checkbox)",
           'class="karte-bild"' not in beides and "klapp-box" not in beides and ".klapp" not in beides)
    nur = album(ordner / "nur", karte_toml(vorlage, faelle["einer"]))
    pruefe("Album nur mit Karte: Hinweis nennt nur die Karte", "es fehlen aber die Karte." in nur)
    aus = album(ordner / "aus", karte_toml(vorlage, {"karte": {"anzeigen": False}, "wegpunkt": faelle["einer"]["wegpunkt"]}))
    pruefe("anzeigen = false: kein Abschnitt, kein Bild, keine Daten, kein Hinweis",
           "<album-karte" not in aus and 'id="karte-1"' not in aus and '"karte"' not in aus
           and 'customElements.define("album-karte"' not in aus and "<noscript>" not in aus)

    readme = (REPO / "README.md").read_text(encoding="utf-8")
    block = re.search(r"^\[karte\].*?(?=^```|^\[\[wanderung\]\])", readme, flags=re.S | re.M).group(0)
    block = block.replace("[karte]", f"[karte]\nkacheln = {fa.toml_str(vorlage)}", 1)
    pruefe("README-Beispiel der Karte baut", not album(ordner / "readme", block).startswith("FEHLER"))


# ── Teil 2: Datumsformat Python gegen JavaScript ──

def teil_format() -> None:
    print("Datumsformat Python gegen format.js")
    node = shutil.which("node")
    if not node:
        print("  – übersprungen: node nicht gefunden")
        return
    paare = [("2026-07-12", "2026-07-12"), ("2026-07-12", "2026-07-26"), ("2026-07-28", "2026-08-03"),
             ("2026-12-28", "2027-01-03"), ("2026-08-06", "2026-08-04"), ("2026-01-01", "2026-12-31")]
    js = (f"global.window=global;require({json.dumps(str(REPO / 'widgets' / 'gemeinsam' / 'format.js'))});"
          f"const p={json.dumps(paare)};console.log(JSON.stringify(p.map(([a,b])=>[AlbumFormat.datum(a),AlbumFormat.zeitraum(a,b)])))")
    lauf = subprocess.run([node, "-e", js], capture_output=True, text=True)
    try:
        js_erg = json.loads(lauf.stdout)
    except ValueError:
        pruefe("format.js läuft", False, lauf.stderr[-300:])
        return
    py_erg = [[fa.datum_text(dt.date.fromisoformat(a)), fa.zeitraum_text(dt.date.fromisoformat(a), dt.date.fromisoformat(b))]
              for a, b in paare]
    pruefe("datum und zeitraum gleich wie in Python", js_erg == py_erg, f"{js_erg} != {py_erg}")


# ── Teil 3: Widget im Browser ──

BROWSER_JS = r"""
const {chromium}=require('playwright');
const [,,beides,ohneListe]=process.argv,erg={};
function zustand(p){return p.evaluate(()=>{const a=document.querySelector('album-abschnitt[titel=Karte]'),k=document.querySelector('album-karte'),r=k.shadowRoot;
  return {offen:a.hasAttribute('offen'),aktiv:k.hasAttribute('aktiv'),hoehe:k.getBoundingClientRect().height,
  links:r.querySelectorAll('a.pin').length,pins:r.querySelectorAll('.pin').length,eintraege:r.querySelectorAll('li').length,
  an:[...r.querySelectorAll('li')].map(l=>l.classList.contains('an')),route:!!r.querySelector('polyline'),
  bild:!!(r.querySelector('img')&&r.querySelector('img').naturalWidth),hash:location.hash}})}
(async()=>{const b=await chromium.launch();
 for(const [n,w] of [['desktop',1200],['handy',390]]){
   const p=await b.newPage({viewport:{width:w,height:900}});const fehler=[];p.on('pageerror',e=>fehler.push(e.message));
   await p.goto('file://'+beides);await p.waitForTimeout(400);const start=await zustand(p);
   if(n==='handy'){await p.locator('album-abschnitt[titel=Karte] >> .kopf').click();await p.waitForTimeout(200)}
   await p.locator('album-karte >> a.pin').nth(1).click();await p.waitForTimeout(300);
   erg[n]={start,klick:await zustand(p),fehler};await p.close()}
 const p=await b.newPage({viewport:{width:1200,height:900}});await p.goto('file://'+ohneListe);await p.waitForTimeout(400);
 erg.ohneListe=await zustand(p);
 const c=await b.newContext({javaScriptEnabled:false,viewport:{width:1200,height:900}});const q=await c.newPage();
 await q.goto('file://'+beides);
 erg.ohneJs=await q.evaluate(()=>({display:[...document.querySelectorAll('album-abschnitt')].map(a=>getComputedStyle(a).display),
   hinweis:document.querySelector('.ohne-js').getBoundingClientRect().height>0}));
 console.log(JSON.stringify(erg));await b.close();process.exit(0)})();
"""


def teil_browser(ordner: Path, vorlage: str) -> None:
    print("Widget im Browser (Playwright)")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        print("  – übersprungen: node mit Playwright nicht gefunden")
        return
    with open(HIER / "testdaten" / "faelle.toml", "rb") as f:
        faelle = {x["name"]: x for x in tomllib.load(f)["fall"]}
    album(ordner / "ohne-liste", karte_toml(vorlage, faelle["ohne-liste"]))
    js = ordner / "pruefen_browser.js"
    js.write_text(BROWSER_JS, encoding="utf-8")
    lauf = subprocess.run([node, str(js), str(ordner / "beides" / "album.html"), str(ordner / "ohne-liste" / "album.html")],
                          capture_output=True, text=True, timeout=120)
    try:
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        pruefe("Browser-Lauf", False, (lauf.stderr or lauf.stdout)[-400:])
        return
    d, h = erg["desktop"], erg["handy"]
    pruefe("keine JavaScript-Fehler", not d["fehler"] and not h["fehler"], "; ".join(d["fehler"] + h["fehler"]))
    pruefe("Kartenbild, Route, 4 Marken und 4 Einträge", d["start"]["aktiv"] and d["start"]["bild"] and d["start"]["route"]
           and d["start"]["links"] == 4 and d["start"]["eintraege"] == 4, str(d["start"]))
    pruefe("Desktop: Abschnitt offen; Klick auf Marke 2 hebt Eintrag 2 hervor, ohne Anker",
           d["start"]["offen"] and d["klick"]["an"] == [False, True, False, False] and d["klick"]["hash"] == "", str(d["klick"]))
    pruefe("Handy: Abschnitt zu, nach dem Aufklappen hebt der Klick Eintrag 2 hervor",
           not h["start"]["offen"] and h["start"]["hoehe"] == 0 and h["klick"]["an"] == [False, True, False, False], str(h))
    o = erg["ohneListe"]
    pruefe("ohne Liste: Marken nicht anklickbar, keine Liste", o["pins"] == 2 and o["links"] == 0 and o["eintraege"] == 0, str(o))
    o = erg["ohneJs"]
    pruefe("ohne JavaScript: weder Pillen noch Abstand, dafür der Hinweis",
           o["display"] == ["none", "none"] and o["hinweis"], str(o))


def main() -> None:
    if any(a not in ("--ohne-browser",) for a in sys.argv[1:]):
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as tmp, kachelserver() as server:
        ordner = Path(tmp)
        teil_python(ordner, server.vorlage)
        teil_format()
        if "--ohne-browser" not in sys.argv:
            teil_browser(ordner, server.vorlage)
    if fehlgeschlagen:
        print(f"\n{len(fehlgeschlagen)} Prüfung(en) fehlgeschlagen.")
        sys.exit(1)
    print("\nAlle Prüfungen bestanden.")


if __name__ == "__main__":
    main()
