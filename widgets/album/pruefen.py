#!/usr/bin/env python3
"""End-to-End-Prüfung des Gesamtalbums (testseite.py): alle Widgets zusammen in einem normalen Album.

Aufruf:  python widgets/album/pruefen.py [--ohne-browser]

Teil 1 (immer, nur Python): Die Testdaten sind deterministisch; das Album baut ohne Hinweis; die Seite enthält
Stationen, Karte, drei Wanderungen, Raster mit 13 Fotos und zwei Panoramen und die Großansicht, jeweils mit ihrer
Component; sie lädt nichts nach (G1) und enthält keine EXIF-Daten (G3).
Teil 2 (wenn `node` mit Playwright da ist): das Album im Browser an Desktop (hell) und Handy (dunkel): keine
JavaScript-Fehler, keine Anfragen außer file:, data: und blob:, alle Components aktiv, Abschnitte am Desktop
offen und am Handy zu, Großansicht aus dem Raster und aus einer Wanderung, Panoramen rendern; ohne JavaScript
Hinweis, Raster und einfache Großansicht.

Ende mit Exit-Code 1, sobald eine Prüfung fehlschlägt. Es geht nichts ins Internet.
"""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent

spec = importlib.util.spec_from_file_location("album_testseite", HIER / "testseite.py")
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)

fehlgeschlagen = []

WANDERUNGEN = ["Dreitagestour über den Grat", "Auf den Hausberg", "Runde um den See"]
TOURFOTOS = [6, 2, 3]   # Fotos je Wanderung
FOTOS, PANORAMEN, STATIONEN, WEGPUNKTE = 13, 2, 6, 6


def pruefe(name: str, ok: bool, info: str = "") -> None:
    print(f"  {'✔' if ok else '✘'} {name}" + (f"  ({info})" if info and not ok else ""))
    if not ok:
        fehlgeschlagen.append(name)


def inhalt(ordner: Path) -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ordner.iterdir()) if p.is_file()}


# ── Teil 1: Testdaten und Bau ──

def teil_bau(tmp: Path, vorlage: str) -> Path:
    print("Testdaten und Bau")
    a, b = tmp / "a", tmp / "b"
    ts.erzeugen.erzeugen(a, "http://example.invalid/{z}/{x}/{y}.png")
    ts.erzeugen.erzeugen(b, "http://example.invalid/{z}/{x}/{y}.png")
    pruefe("Testdaten sind deterministisch", inhalt(a) == inhalt(b))

    o = tmp / "album"
    lauf = ts.album_bauen(o, vorlage)
    pruefe("Album baut", lauf.returncode == 0, (lauf.stdout + lauf.stderr)[-400:])
    if lauf.returncode:
        return o / "album.html"
    pruefe("Bau ohne Hinweis und Warnung", not re.search(r"Hinweis|Warnung", lauf.stdout + lauf.stderr),
           (lauf.stdout + lauf.stderr)[-400:])

    t = (o / "album.html").read_text(encoding="utf-8")
    for el in ("stationen", "karte", "wanderung", "panorama", "raster", "grossansicht", "abschnitt"):
        pruefe(f"Component album-{el} eingebettet", f'customElements.define("album-{el}"' in t)
    pruefe("Stationen und Karte je ein Abschnitt",
           '<album-abschnitt titel="Stationen"><album-stationen data-daten="stationen">' in t
           and '<album-abschnitt titel="Karte"><album-karte data-daten="karte">' in t)
    gefunden = re.findall(r'<album-abschnitt titel="([^"]*)"><album-wanderung data-daten="wanderung-(\d)">', t)
    pruefe("Drei Wanderungen in Reihenfolge, je ein Abschnitt",
           gefunden == [(w, str(i)) for i, w in enumerate(WANDERUNGEN, 1)], str(gefunden))
    pruefe(f"Raster mit {FOTOS} Fotos", len(re.findall(r'<figure class="foto" id="foto-\d+"', t)) == FOTOS)
    pruefe(f"{PANORAMEN} Panoramen im Raster", len(re.findall(r'<album-panorama data-daten="panorama-\d">', t)) == PANORAMEN)
    pruefe("Großansicht ohne JavaScript für jedes Foto", all(f'id="gross-{k}"' in t for k in range(1, FOTOS + 1)))
    daten = json.loads(re.search(r'<script type="application/json" id="album-daten">(.*?)</script>', t, re.S).group(1))["widgets"]
    pruefe(f"{STATIONEN} Stationen", len(daten["stationen"]["eintraege"]) == STATIONEN)
    pruefe(f"Karte mit {WEGPUNKTE} Wegpunkten als Route", len(daten["karte"]["wegpunkte"]) == WEGPUNKTE
           and daten["karte"]["route"] is True)
    pruefe("Erste Wanderung hat drei Etappen", len(daten["wanderung-1"]["etappen"]) == 3)
    pruefe("Kein Verweis auf den Kachelserver oder eine andere Adresse (G1)",
           "127.0.0.1" not in t and not re.search(r'(src|href)="(https?:)?//', t))
    jpegs = [base64.b64decode(m) for m in re.findall(r"/9j/[A-Za-z0-9+/]+=*", t)]
    pruefe("Keine EXIF-Daten in eingebetteten JPEGs (G3)", jpegs and not any(b"Exif\0" in j[:200] for j in jpegs),
           f"{len(jpegs)} JPEGs")
    return o / "album.html"


# ── Teil 2: im Browser ──

BROWSER_JS = r"""
const {chromium}=require('playwright');
const datei=process.argv[2],erg={};
const NAMEN=['stationen','karte','wanderung','panorama','raster','grossansicht','abschnitt'];
function zustand(p){return p.evaluate(NAMEN=>{
  const abschnitte=[...document.querySelectorAll('album-abschnitt')].map(a=>({titel:a.getAttribute('titel'),offen:a.hasAttribute('offen'),
    hoehe:a.firstElementChild.getBoundingClientRect().height}));
  const s=document.querySelector('album-stationen').shadowRoot;
  return {definiert:NAMEN.filter(n=>!customElements.get('album-'+n)),abschnitte,
    stationen:s?s.querySelectorAll('li').length:0,
    aktiv:['stationen','karte','wanderung','raster'].map(n=>[...document.querySelectorAll('album-'+n)].every(e=>e.hasAttribute('aktiv')))}},NAMEN)}
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 for(const [n,w,h,thema] of [['desktop',1200,900,'light'],['handy',390,800,'dark']]){
   const p=await b.newPage({viewport:{width:w,height:h},colorScheme:thema});const fehler=[],fremd=[];
   p.on('pageerror',e=>fehler.push(e.message));p.on('console',m=>{if(m.type()==='error')fehler.push(m.text())});
   p.on('request',r=>{if(!/^(file|data|blob):/.test(r.url()))fremd.push(r.url().slice(0,80))});
   await p.goto('file://'+datei);await p.waitForTimeout(800);
   const r={start:await zustand(p)};
   r.hintergrund=await p.evaluate(()=>getComputedStyle(document.body).backgroundColor);
   // alle Abschnitte öffnen (am Handy sind sie zu)
   for(const a of await p.$$('album-abschnitt:not([offen])')){await a.scrollIntoViewIfNeeded();await (await a.$('.kopf')).click();await p.waitForTimeout(150)}
   r.geoeffnet=await zustand(p);
   r.wanderungen=await p.evaluate(()=>[...document.querySelectorAll('album-wanderung')].map(e=>e.getBoundingClientRect().height));
   // Großansicht aus dem Raster: öffnen, blättern, schließen
   await p.locator('figure.foto a.mat').first().scrollIntoViewIfNeeded();
   await p.locator('figure.foto a.mat').first().click();await p.waitForTimeout(400);
   const ga=()=>p.evaluate(()=>{const g=document.querySelector('album-grossansicht');return {offen:g.hasAttribute('offen'),
     zaehler:(g.shadowRoot.querySelector('.lb-zahl')||{}).textContent||''}});
   r.raster={auf:await ga()};
   await p.click('album-grossansicht .weiter');await p.waitForTimeout(300);r.raster.weiter=await ga();
   await p.click('album-grossansicht .zu');await p.waitForTimeout(300);r.raster.zu=await ga();
   // Großansicht aus der ersten Wanderung
   await p.evaluate(()=>{document.addEventListener('album-grossansicht',e=>{window.__d=e.detail},true);
     document.querySelector('album-wanderung').scrollIntoView()});await p.waitForTimeout(400);
   // wie ein Nutzer: erstes Foto der Liste „Unterwegs“ wählen, dann das Foto im Detail anklicken
   await p.locator('album-wanderung').first().locator('li:has(.mini)').first().click();await p.waitForTimeout(300);
   await p.evaluate(()=>document.querySelector('album-wanderung').shadowRoot.querySelector('.detail .pp').click());
   await p.waitForTimeout(400);
   r.tour=await p.evaluate(()=>({offen:document.querySelector('album-grossansicht').hasAttribute('offen'),
     bilder:((window.__d||{}).bilder||[]).length}));
   await p.click('album-grossansicht .zu');await p.waitForTimeout(300);
   // Panoramen: sichtbar machen, dann muss eine Leinwand mit Inhalt da sein
   r.panoramen=[];
   for(const e of await p.$$('album-panorama')){await e.scrollIntoViewIfNeeded();await p.waitForTimeout(800);
     r.panoramen.push(await e.evaluate(e=>({aktiv:e.hasAttribute('aktiv'),leinwand:!!(e.shadowRoot&&e.shadowRoot.querySelector('canvas')),
       hoehe:e.getBoundingClientRect().height})))}
   r.fehler=fehler;r.fremd=fremd;erg[n]=r;await p.close()}
 const c=await b.newContext({javaScriptEnabled:false,viewport:{width:1200,height:900}});const p=await c.newPage();
 await p.goto('file://'+datei);
 erg.ohneJs=await p.evaluate(()=>({hinweis:document.querySelector('.ohne-js').getBoundingClientRect().height>0,
   fotos:[...document.querySelectorAll('figure.foto')].filter(f=>f.getBoundingClientRect().height>0).length,
   panoramen:[...document.querySelectorAll('figure.pano img')].filter(i=>i.getBoundingClientRect().height>0).length}));
 await p.locator('figure.foto a.mat').first().click();await p.waitForTimeout(200);
 erg.ohneJs.gross=await p.evaluate(()=>[...document.querySelectorAll('.gross')].filter(g=>g.getClientRects().length>0).map(g=>g.id));
 console.log(JSON.stringify(erg));await b.close();process.exit(0)})();
"""


def teil_browser(album: Path) -> None:
    print("Album im Browser (Playwright)")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        print("  – übersprungen: node mit Playwright nicht gefunden")
        return
    js = album.parent / "pruefen_browser.js"
    js.write_text(BROWSER_JS, encoding="utf-8")
    lauf = subprocess.run([node, str(js), str(album)], capture_output=True, text=True, timeout=300)
    try:
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        pruefe("Browser-Lauf", False, (lauf.stderr or lauf.stdout)[-400:])
        return
    hintergrund = {}
    for n in ("desktop", "handy"):
        r = erg[n]
        s, g = r["start"], r["geoeffnet"]
        hintergrund[n] = r["hintergrund"]
        pruefe(f"{n}: keine JavaScript-Fehler", not r["fehler"], "; ".join(r["fehler"])[:300])
        pruefe(f"{n}: keine Anfragen nach außen (G1)", not r["fremd"], ", ".join(r["fremd"][:3]))
        pruefe(f"{n}: alle Components definiert und aktiv", not s["definiert"] and all(s["aktiv"]), str(s))
        offen = [a["offen"] for a in s["abschnitte"]]
        pruefe(f"{n}: {len(offen)} Abschnitte, " + ("alle offen" if n == "desktop" else "alle zu"),
               len(offen) == 2 + len(WANDERUNGEN) and all(o == (n == "desktop") for o in offen), str(s["abschnitte"]))
        pruefe(f"{n}: alle Abschnitte offen mit Inhalt", all(a["offen"] and a["hoehe"] > 0 for a in g["abschnitte"]),
               str(g["abschnitte"]))
        pruefe(f"{n}: {STATIONEN} Stationen", g["stationen"] == STATIONEN, str(g["stationen"]))
        pruefe(f"{n}: drei Wanderungen mit Inhalt", len(r["wanderungen"]) == 3 and all(h > 200 for h in r["wanderungen"]),
               str(r["wanderungen"]))
        ra = r["raster"]
        pruefe(f"{n}: Großansicht aus dem Raster öffnen, blättern, schließen",
               ra["auf"]["offen"] and ra["weiter"]["offen"] and ra["auf"]["zaehler"] == f"1 / {FOTOS}"
               and ra["weiter"]["zaehler"] == f"2 / {FOTOS}"
               and not ra["zu"]["offen"], str(ra))
        pruefe(f"{n}: Großansicht aus der Dreitagestour mit ihren {TOURFOTOS[0]} Fotos",
               r["tour"]["offen"] and r["tour"]["bilder"] == TOURFOTOS[0], str(r["tour"]))
        pruefe(f"{n}: {PANORAMEN} Panoramen rendern", len(r["panoramen"]) == PANORAMEN
               and all(p["aktiv"] and p["leinwand"] and p["hoehe"] > 100 for p in r["panoramen"]), str(r["panoramen"]))
    pruefe("Hell und dunkel unterscheiden sich", hintergrund["desktop"] != hintergrund["handy"], str(hintergrund))
    o = erg["ohneJs"]
    pruefe("Ohne JavaScript: Hinweis, alle Fotos und Panoramen sichtbar",
           o["hinweis"] and o["fotos"] == FOTOS and o["panoramen"] == PANORAMEN, str(o))
    pruefe("Ohne JavaScript: Klick öffnet die einfache Großansicht", o["gross"] == ["gross-1"], str(o["gross"]))


def main() -> None:
    ohne_browser = "--ohne-browser" in sys.argv[1:]
    with ts.Kachelserver() as server, tempfile.TemporaryDirectory() as tmp:
        album = teil_bau(Path(tmp), server.vorlage)
        if not ohne_browser and album.exists():
            teil_browser(album)
    if fehlgeschlagen:
        print(f"\n{len(fehlgeschlagen)} Prüfung(en) fehlgeschlagen.")
        sys.exit(1)
    print("\nAlle Prüfungen bestanden.")


if __name__ == "__main__":
    main()
