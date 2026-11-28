#!/usr/bin/env python3
"""Prüfungen für die Wanderung: Aufbereitung in fotoalbum.py und, falls vorhanden, das Widget im Browser.

Aufruf:  python widgets/wanderung/pruefen.py [--ohne-browser]

Teil 1 (immer, nur Python): Kennzahlen der Bergfex-Referenztour (WANDERUNG.md 4.3), GPX-Sonderfälle (4.1),
Halt per lat/lon (3.1), alle Fehlerfälle aus 3.2 und eine Etappe ohne Strecke.
Teil 2 (wenn `node` und Playwright da sind): das Widget im Browser mit Fällen, die früher Fehler hatten:
Start in einem versteckten Abschnitt, Etappe ohne Strecke, mehrere Mausrad-Ereignisse, Klick auf die Karte
schließt das Foto-Fenster, Profil bei Etappen ohne Höhe. Fehlt Playwright, wird Teil 2 übersprungen.

Ende mit Exit-Code 1, sobald eine Prüfung fehlschlägt. Es geht nichts ins Internet.
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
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
    # widgets/wanderung/testseite.py (Kachelserver); per Pfad laden, "testseite" ist schon das gemeinsame Modul
    import importlib.util
    spec = importlib.util.spec_from_file_location("testseite_wanderung", HIER / "testseite.py")
    ts_wanderung = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ts_wanderung)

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
        if "--ohne-browser" not in sys.argv:
            teil_browser(ordner, gpx)
    if fehlgeschlagen:
        print(f"\n{len(fehlgeschlagen)} Prüfung(en) fehlgeschlagen.")
        sys.exit(1)
    print("\nAlle Prüfungen bestanden.")


if __name__ == "__main__":
    main()
