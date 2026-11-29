#!/usr/bin/env python3
"""Prüfungen für die Stationen: Aufbereitung und Bau in fotoalbum.py und, falls vorhanden, das Widget im Browser.

Aufruf:  python widgets/stationen/pruefen.py [--ohne-browser]

Teil 1 (immer, nur Python): Datenformat (STATIONEN.md 4.1), Fehlerfälle (3.2), Bau eines Albums mit und ohne
Stationen (Abschnitt, Daten, Hinweis ohne JavaScript), das Beispiel aus README.md.
Teil 2 (wenn `node` und Playwright da sind): das gebaute Album im Browser: Einträge und Symbole, Startzustand
des Abschnitts an Desktop (offen) und Handy (zu), Klick, und ohne JavaScript weder Pille noch Abstand, dafür
der Hinweis. Fehlt Playwright, wird Teil 2 übersprungen.

Ende mit Exit-Code 1, sobald eine Prüfung fehlschlägt. Es geht nichts ins Internet.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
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
    """Ruft f auf, ohne dessen Ausgaben; gibt (Ergebnis, Fehlermeldung oder None) zurück."""
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            return f(*a, **k), None
        except SystemExit as e:
            return None, str(e)


def readme_stationen() -> str:
    """Die [[station]]-Blöcke aus dem Beispiel in README.md."""
    text = (REPO / "README.md").read_text(encoding="utf-8")
    bloecke = re.findall(r"^\[\[station\]\].*?(?=^\[|^```)", text, flags=re.S | re.M)
    return "\n".join(bloecke)


def album(ordner: Path, stationen: str, panorama: bool = False) -> str:
    """Baut ein kleines Album in ordner und liefert das HTML."""
    from PIL import Image
    ordner.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (900, 600), (86, 150, 214)).save(ordner / "foto.jpg", quality=80)
    toml = 'titel = "Prüfung"\n\n[[bild]]\ndatei = "foto.jpg"\n\n'
    if panorama:
        Image.new("RGB", (2400, 400), (112, 180, 98)).save(ordner / "pano.jpg", quality=80)
        toml += '[[bild]]\ndatei = "pano.jpg"\npanorama = true\n\n'
    (ordner / "album.toml").write_text(toml + stationen, encoding="utf-8")
    lauf = subprocess.run([sys.executable, str(REPO / "fotoalbum.py"), "build", str(ordner)],
                          capture_output=True, text=True)
    if lauf.returncode:
        return "FEHLER: " + lauf.stderr
    return (ordner / "album.html").read_text(encoding="utf-8")


def widgetdaten(seite: str) -> dict:
    m = re.search(r'<script type="application/json" id="album-daten">(.*?)</script>', seite, flags=re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))["widgets"] if m else {}


# ── Teil 1: Aufbereitung und Bau ──

def teil_python(ordner: Path) -> None:
    print("Aufbereitung und Bau (fotoalbum.py)")
    d, f = still(fa.stationen_daten, {"station": [
        {"name": "Ferienwohnung", "text": "Dorfstraße 1", "symbol": "haus"},
        {"name": " Tag 1 ", "text": "Wanderung"},
        {"text": "nur Text", "symbol": " BERG ", "name": ""},
        {"name": 2026, "unbekannter_schluessel": 1},
    ]})
    pruefe("Datenformat (4.1): Symbol immer da, leere Felder fehlen, Text getrimmt, Zahl als Text",
           f is None and d == {"version": 1, "eintraege": [
               {"name": "Ferienwohnung", "text": "Dorfstraße 1", "symbol": "haus"},
               {"name": "Tag 1", "text": "Wanderung", "symbol": "punkt"},
               {"text": "nur Text", "symbol": "berg"},
               {"name": "2026", "symbol": "punkt"}]}, f or str(d))
    pruefe("keine Stationen: None", still(fa.stationen_daten, {})[0] is None)
    _, f = still(fa.stationen_daten, {"station": [{"name": "a"}, {"symbol": "haus"}]})
    pruefe("Fehler: Station ohne name und text", f is not None and "Station 2: 'name' oder 'text'" in f, f or "kein Abbruch")
    _, f = still(fa.stationen_daten, {"station": [{"name": "a", "symbol": "rakete"}]})
    pruefe("Fehler: unbekanntes Symbol nennt die verfügbaren", f is not None and "'rakete'" in f and "haus" in f,
           f or "kein Abbruch")

    mit = album(ordner / "mit", readme_stationen())
    w = widgetdaten(mit)
    pruefe("README-Beispiel baut", not mit.startswith("FEHLER"), mit[:300])
    pruefe("Album mit Stationen: Daten, Abschnitt und Component",
           w.get("stationen", {}).get("eintraege", [{}])[0].get("symbol") == "haus"
           and '<album-abschnitt titel="Stationen"><album-stationen data-daten="stationen">' in mit
           and 'customElements.define("album-stationen"' in mit and 'customElements.define("album-abschnitt"' in mit)
    pruefe("Album mit Stationen: Hinweis ohne JavaScript", "<noscript>" in mit and "es fehlen aber die Stationen" in mit)
    pruefe("Album mit Stationen: keine alte Zeitleiste mehr im HTML", 'class="zeitleiste"' not in mit)

    ohne = album(ordner / "ohne", "")
    # Seit dem Raster (RASTER.md 9) hat jedes Album den JSON-Block und Code; hier zählt, dass nichts der Stationen da ist
    pruefe("Album ohne Stationen: kein Abschnitt, keine Daten, kein Hinweis, kein Code",
           "<album-abschnitt" not in ohne and '"stationen"' not in ohne and "<noscript>" not in ohne
           and 'customElements.define("album-stationen"' not in ohne and 'customElements.define("album-abschnitt"' not in ohne)

    beides = album(ordner / "beides", readme_stationen(), panorama=True)
    w = widgetdaten(beides)
    pruefe("Album mit Stationen und Panorama: beide Widgets", "stationen" in w and "panorama-1" in w
           and 'customElements.define("album-panorama"' in beides)


# ── Teil 2: Widget im Browser ──

BROWSER_JS = r"""
const {chromium}=require('playwright');
const datei=process.argv[2],erg={};
function zustand(p){return p.evaluate(()=>{const a=document.querySelector('album-abschnitt'),s=document.querySelector('album-stationen');
  return {offen:a.hasAttribute('offen'),aktiv:s.hasAttribute('aktiv'),hoehe:s.getBoundingClientRect().height,
  eintraege:s.shadowRoot.querySelectorAll('li').length,symbole:s.shadowRoot.querySelectorAll('li svg').length}})}
(async()=>{const b=await chromium.launch();
 for(const [n,w] of [['desktop',1200],['handy',390]]){
   const p=await b.newPage({viewport:{width:w,height:900}});const fehler=[];p.on('pageerror',e=>fehler.push(e.message));
   await p.goto('file://'+datei);await p.waitForTimeout(300);const start=await zustand(p);
   await p.locator('album-abschnitt >> .kopf').click();await p.waitForTimeout(100);
   erg[n]={start,klick:await zustand(p),fehler};await p.close()}
 const c=await b.newContext({javaScriptEnabled:false,viewport:{width:1200,height:900}});const p=await c.newPage();
 await p.goto('file://'+datei);
 erg.ohneJs=await p.evaluate(()=>{const a=document.querySelector('album-abschnitt'),h=document.querySelector('.ohne-js');
   return {display:getComputedStyle(a).display,hinweis:!!h&&h.getBoundingClientRect().height>0}});
 console.log(JSON.stringify(erg));await b.close();process.exit(0)})();
"""


def teil_browser(ordner: Path) -> None:
    print("Widget im Browser (Playwright)")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        print("  – übersprungen: node mit Playwright nicht gefunden")
        return
    js = ordner / "pruefen_browser.js"
    js.write_text(BROWSER_JS, encoding="utf-8")
    lauf = subprocess.run([node, str(js), str(ordner / "mit" / "album.html")], capture_output=True, text=True,
                          timeout=120)
    try:
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        pruefe("Browser-Lauf", False, (lauf.stderr or lauf.stdout)[-400:])
        return
    d, h = erg["desktop"], erg["handy"]
    pruefe("keine JavaScript-Fehler", not d["fehler"] and not h["fehler"], "; ".join(d["fehler"] + h["fehler"]))
    pruefe("Einträge und Symbole gezeichnet (2 Einträge, 1 Symbol)",
           d["start"]["aktiv"] and d["start"]["eintraege"] == 2 and d["start"]["symbole"] == 1, str(d["start"]))
    pruefe("Desktop: Abschnitt offen, Klick schließt", d["start"]["offen"] and d["start"]["hoehe"] > 0
           and not d["klick"]["offen"] and d["klick"]["hoehe"] == 0, str(d))
    pruefe("Handy: Abschnitt zu, Klick öffnet", not h["start"]["offen"] and h["start"]["hoehe"] == 0
           and h["klick"]["offen"] and h["klick"]["hoehe"] > 0, str(h))
    o = erg["ohneJs"]
    pruefe("ohne JavaScript: weder Pille noch Abstand, dafür der Hinweis", o["display"] == "none" and o["hinweis"], str(o))


def main() -> None:
    if any(a not in ("--ohne-browser",) for a in sys.argv[1:]):
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        teil_python(ordner)
        if "--ohne-browser" not in sys.argv:
            teil_browser(ordner)
    if fehlgeschlagen:
        print(f"\n{len(fehlgeschlagen)} Prüfung(en) fehlgeschlagen.")
        sys.exit(1)
    print("\nAlle Prüfungen bestanden.")


if __name__ == "__main__":
    main()
