#!/usr/bin/env python3
"""Prüfungen für die Großansicht: Testseite samt Grundansicht und, falls vorhanden, die Component im Browser.

Aufruf:  python widgets/grossansicht/pruefen.py [--ohne-browser]

Teil 1 (immer, nur Python): Die Testseite baut; jede Fallseite mit Raster hat die Grundansicht nach
GRUNDANSICHT.md 5 (foto-k, vorschau-k, gross-k, voll-k, Links zurück, weiter und schließen, Datum genau dann,
wenn das Raster eins schickt); jedes Bild steht genau einmal in der Seite; die Component und ihre gemeinsamen
Dateien sind eingebettet (GROSSANSICHT.md 15).
Teil 2 (wenn `node` mit Playwright da ist): die Component im Browser: Öffnen, Zähler, Texte, Blättern per Knopf,
Taste und Wischen, Grenzen, Schließen auf allen Wegen, Verlauf, Fokus, Speichern, höchstens 4 Blob-URLs,
Einpassen, Hell/Dunkel, Ereignis bei offener Großansicht, #gross-k mit JavaScript wirkungslos, ohne JavaScript
öffnen, blättern, schließen per Link; dazu ein Bildvergleich mit dem Beispielalbum (fotoalbum.py build).

Ende mit Exit-Code 1, sobald eine Prüfung fehlschlägt. Es geht nichts ins Internet.
"""
from __future__ import annotations

import datetime as dt
import html.parser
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


# ── Teil 1: Testseite und Grundansicht ──

class Elemente(html.parser.HTMLParser):
    """Sammelt Elemente mit id und die Links und Texte innerhalb von .gross."""

    def __init__(self):
        super().__init__()
        self.ids: dict[str, list[tuple[str, dict]]] = {}
        self.gross: dict[str, dict] = {}
        self._gross = None
        self._tiefe = 0
        self._span = False
        self.figuren: list[dict] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.setdefault(a["id"], []).append((tag, a))
        if tag == "figure" and "foto" in (a.get("class") or "").split():
            self.figuren.append(a)
        if self._gross is not None and tag not in ("img", "path", "circle", "br"):
            self._tiefe += 1
        if tag == "div" and a.get("class") == "gross":
            self._gross = {"links": {}, "texte": [], "bild": None}
            self.gross[a["id"]] = self._gross
            self._tiefe = 1
            return
        if self._gross is not None:
            if tag == "a":   # nach der gross-…-Klasse; weitere Klassen wie rund oder nav zählen nicht
                art = next((c for c in (a.get("class") or "").split() if c.startswith("gross-")), a.get("class"))
                self._gross["links"][art] = a.get("href")
            if tag == "img":
                self._gross["bild"] = a.get("id")
            if tag == "span":
                self._span = True
                self._gross["texte"].append([a.get("class") or "", ""])

    def handle_endtag(self, tag):
        if self._gross is None or tag in ("img", "path", "circle", "br"):
            return
        if tag == "span":
            self._span = False
        self._tiefe -= 1
        if self._tiefe == 0:
            self._gross = None

    def handle_data(self, data):
        if self._gross is not None and self._span:
            self._gross["texte"][-1][1] += data


def grundansicht_pruefen(name: str, seite: str) -> None:
    p = Elemente()
    p.feed(seite)
    n = len(p.figuren)
    fehler = []
    for k, fig in enumerate(p.figuren, 1):
        if fig.get("id") != f"foto-{k}":
            fehler.append(f"figure {k}: id {fig.get('id')}")
        for kennung, tag in ((f"foto-{k}", "figure"), (f"vorschau-{k}", "img"), (f"gross-{k}", "div"), (f"voll-{k}", "img")):
            treffer = p.ids.get(kennung, [])
            if len(treffer) != 1 or treffer[0][0] != tag:
                fehler.append(f"{kennung}: {len(treffer)}× {[t for t, _ in treffer]}")
        g = p.gross.get(f"gross-{k}")
        if not g:
            continue
        soll = {"gross-zu": f"#foto-{k}"}
        if k > 1:
            soll["gross-zurueck"] = f"#gross-{k - 1}"
        if k < n:
            soll["gross-weiter"] = f"#gross-{k + 1}"
        if g["links"] != soll:
            fehler.append(f"gross-{k}: Links {g['links']}")
        if g["bild"] != f"voll-{k}":
            fehler.append(f"gross-{k}: Bild {g['bild']}")
        datum = fig.get("data-datum")
        daten = [t for c, t in g["texte"] if "gross-datum" in c.split()]
        if daten != ([fa.datum_text(dt.date.fromisoformat(datum))] if datum else []):
            fehler.append(f"gross-{k}: Datum {daten} statt {datum}")
    if list(p.gross) != [f"gross-{k}" for k in range(1, n + 1)]:
        fehler.append(f"Reihenfolge der gross-k: {list(p.gross)}")
    pruefe(f"{name}: Grundansicht mit {n} Fotos nach GRUNDANSICHT 5", n > 0 and not fehler, "; ".join(fehler[:5]))


def bilder_einmal(name: str, seite: str) -> None:
    # je <img> zählt jede Fassung einmal (srcset nennt jede nur einmal; früher wiederholte src die 480er)
    roh = [x for tag in re.findall(r"<img [^>]*>", seite) for x in set(re.findall(r"base64,([A-Za-z0-9+/=]{200,})", tag))]
    roh += re.findall(r'<script type="application/octet-stream"[^>]*>([^<]+)</script>', seite)
    doppelt = len(roh) - len(set(roh))
    pruefe(f"{name}: jedes Bild genau einmal in der Seite", roh and not doppelt, f"{doppelt} doppelt")


def teil_python(ordner: Path) -> None:
    print("Testseite und Grundansicht (Python)")
    lauf = subprocess.run([sys.executable, str(HIER / "testseite.py"), str(ordner)], capture_output=True, text=True)
    pruefe("Testseite baut", lauf.returncode == 0, lauf.stderr[-400:])
    if lauf.returncode:
        return
    for name in ("raster", "lang", "einzeln"):
        seite = (ordner / f"{name}-light.html").read_text(encoding="utf-8")
        grundansicht_pruefen(name, seite)
        bilder_einmal(name, seite)
        pruefe(f"{name}: <album-grossansicht thema> umschließt die Großansicht ohne JavaScript",
               re.search(r'<album-grossansicht thema>\s*<div class="gross" id="gross-1">', seite) is not None)
    for name in ("skript", "minimal"):
        bilder_einmal(name, (ordner / f"{name}-light.html").read_text(encoding="utf-8"))
    seite = (ordner / "raster-light.html").read_text(encoding="utf-8")
    pruefe("Component und gemeinsame Dateien eingebettet",
           all(x in seite for x in ("window.AlbumEinbettung=", "window.AlbumZeichnen=", "window.AlbumFormat=",
                                    "window.AlbumKnoepfe=", 'customElements.define("album-grossansicht"')))
    pruefe("Beispielalbum gebaut", (ordner / "beispielalbum.html").is_file())
    album = (ordner / "beispielalbum.html").read_text(encoding="utf-8")
    grundansicht_pruefen("Beispielalbum", album)
    bilder_einmal("Beispielalbum", album)
    pruefe("Beispielalbum: Component eingebunden, alte Großansicht entfernt",
           'customElements.define("album-grossansicht"' in album and "<album-grossansicht thema>" in album
           and 'id="lb"' not in album and "lbZu" not in album)


# ── Teil 2: Component im Browser ──

BROWSER_JS = r"""
const {chromium}=require('playwright');const fs=require('fs');
const [,,d,bilder]=process.argv,erg={fehler:[]};
const G=p=>p.evaluate(()=>{const g=document.querySelector('album-grossansicht'),s=g.shadowRoot,q=x=>s.querySelector(x),
  img=q('.lb-mat img'),bu=q('.lb-buehne').getBoundingClientRect(),pad=parseFloat(getComputedStyle(q('.lb')).getPropertyValue('--pad'));
  return {offen:g.hasAttribute('offen'),aktiv:g.hasAttribute('aktiv'),zahl:q('.lb-zahl').textContent,
   unterschrift:q('.lb-unterschrift').textContent,datum:q('.lb-datum').textContent,src:img.getAttribute('src')||'',
   breite:img.getBoundingClientRect().width,hoehe:img.getBoundingClientRect().height,natW:img.naturalWidth,natH:img.naturalHeight,
   buehneW:bu.width-2*pad,buehneH:bu.height-2*pad,zurueck:q('.zurueck').disabled,weiter:q('.weiter').disabled,
   fokus:s.activeElement?s.activeElement.className:(document.activeElement?document.activeElement.tagName+'#'+(document.activeElement.closest('figure')||{}).id:''),
   overflow:document.documentElement.style.overflow,thema:getComputedStyle(q('.thema')).display,dunkel:q('.lb').classList.contains('dunkel'),
   state:JSON.stringify(history.state),hash:location.hash}});
const klick=(p,s)=>p.evaluate(s=>document.querySelector('album-grossansicht').shadowRoot.querySelector(s).click(),s);
const voll=(p,k)=>p.evaluate(k=>document.getElementById('voll-'+k).getAttribute('src'),k);
async function seite(c,name){const p=await c.newPage();p.on('pageerror',e=>erg.fehler.push(name+': '+e.message));
  await p.goto('file://'+d+'/'+name);await p.waitForTimeout(150);return p}
async function wisch(p,dx){await p.evaluate(dx=>{const b=document.querySelector('album-grossansicht').shadowRoot.querySelector('.lb-buehne'),
  r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,
  t=(cx)=>new Touch({identifier:1,target:b,clientX:cx,clientY:y});
  b.dispatchEvent(new TouchEvent('touchstart',{touches:[t(x)],changedTouches:[t(x)],bubbles:true}));
  b.dispatchEvent(new TouchEvent('touchend',{touches:[],changedTouches:[t(x+dx)],bubbles:true}))},dx)}
async function speichern(p){const [dl]=await Promise.all([p.waitForEvent('download'),klick(p,'.speichern')]);
  return {name:dl.suggestedFilename(),inhalt:fs.readFileSync(await dl.path()).toString('base64')}}
(async()=>{const b=await chromium.launch();
 const c=await b.newContext({viewport:{width:1200,height:820},hasTouch:true,acceptDownloads:true});
 /* Raster, Desktop */
 let p=await seite(c,'raster-light.html');const r={};
 r.verlaufVorher=await p.evaluate(()=>history.length);
 await p.click('#foto-2 a');r.sofort=await G(p);await p.waitForTimeout(500);r.auf=await G(p);r.voll2=await voll(p,2);
 r.verlauf=await p.evaluate(()=>history.length);
 await klick(p,'.weiter');await p.waitForTimeout(400);r.weiter=await G(p);
 await p.keyboard.press('ArrowRight');r.rechts=await G(p);await p.keyboard.press('ArrowLeft');r.links=await G(p);
 await wisch(p,-120);r.wischLinks=await G(p);await wisch(p,120);r.wischRechts=await G(p);await wisch(p,30);r.wischKurz=await G(p);
 r.tab=[];for(let i=0;i<3;i++){await p.keyboard.press('Tab');r.tab.push((await G(p)).fokus)}
 await p.keyboard.press('Shift+Tab');r.tab.push((await G(p)).fokus);
 r.speichern=await speichern(p);r.voll3=await voll(p,3);
 r.themaEreignisse=await p.evaluate(()=>{window._n=0;document.addEventListener('album-thema',()=>window._n++);return 0});
 await klick(p,'.thema');r.themaNach=await G(p);r.themaN=await p.evaluate(()=>[window._n,document.documentElement.getAttribute('data-theme')]);
 await p.evaluate(()=>document.documentElement.setAttribute('data-theme','light'));await p.waitForTimeout(50);r.themaZurueck=await G(p);
 await p.keyboard.press('Escape');await p.waitForTimeout(300);r.esc=await G(p);r.verlaufNach=await p.evaluate(()=>history.length);
 await p.click('#foto-1 a');await p.waitForTimeout(100);await p.keyboard.press('ArrowLeft');r.erstes=await G(p);
 await klick(p,'.zu');await p.waitForTimeout(300);r.knopfZu=await G(p);
 await p.click('#foto-7 a');await p.waitForTimeout(500);r.letztes=await G(p);await p.keyboard.press('ArrowRight');r.letztesRechts=await G(p);
 await p.evaluate(()=>{const b=document.querySelector('album-grossansicht').shadowRoot.querySelector('.lb-buehne');b.dispatchEvent(new MouseEvent('click',{bubbles:true}))});
 await p.waitForTimeout(300);r.neben=await G(p);
 await p.click('#foto-3 a');await p.waitForTimeout(150);await p.goBack();await p.waitForTimeout(300);r.zurueckTaste=await G(p);
 await p.click('#foto-3 a');await p.waitForTimeout(150);r.zweitesVorher=await p.evaluate(()=>history.length);
 await p.evaluate(()=>document.querySelector('.foto a').dispatchEvent(new CustomEvent('album-grossansicht',{bubbles:true,composed:true,
   detail:{bilder:[{bild:'voll-5',unterschrift:'Neu'},{bild:'voll-6'}],start:9}})));r.zweitesVerlauf=await p.evaluate(()=>history.length);
 await p.waitForTimeout(200);r.zweites=await G(p);
 await p.evaluate(()=>document.querySelector('album-grossansicht').removeAttribute('offen'));await p.waitForTimeout(300);r.attribut=await G(p);
 r.zweitesVerlaufNach=await p.evaluate(()=>history.length);
 await p.goto('file://'+d+'/raster-light.html#gross-3');await p.waitForTimeout(300);
 r.hash=await p.evaluate(()=>({offen:document.querySelector('album-grossansicht').hasAttribute('offen'),
   sichtbar:[...document.querySelectorAll('.gross')].some(g=>g.getBoundingClientRect().height>0)}));
 erg.raster=r;await p.close();
 /* Raster, Handy, dunkel */
 const h=await b.newContext({viewport:{width:390,height:760},hasTouch:true});
 p=await seite(h,'raster-dark.html');await p.click('#foto-2 a');await p.waitForTimeout(500);
 erg.handy=await G(p);erg.handy.lage=await p.evaluate(()=>{const s=document.querySelector('album-grossansicht').shadowRoot,
   t=s.querySelector('.lb-text').getBoundingClientRect(),z=s.querySelector('.zurueck').getBoundingClientRect(),w=s.querySelector('.weiter').getBoundingClientRect();
   return {unten:z.top>=t.bottom&&w.top>=t.bottom,links:z.left<40,rechts:w.right>350}});
 await p.close();
 /* Bilder nur in <script>-Blöcken */
 p=await seite(c,'skript-light.html');
 await p.evaluate(()=>{window._blobs=new Set();const b=AlbumEinbettung.bildUrl,f=AlbumEinbettung.freigeben;
   AlbumEinbettung.bildUrl=function(id){const u=b(id);if(u&&u.startsWith('blob:')&&id.startsWith('voll-'))_blobs.add(id);return u};
   AlbumEinbettung.freigeben=function(id){_blobs.delete(id);return f(id)}});
 await p.locator('.ausloeser').nth(0).click();const s={max:0};
 for(let i=0;i<7;i++){await p.waitForTimeout(150);s.max=Math.max(s.max,await p.evaluate(()=>_blobs.size));await p.keyboard.press('ArrowRight')}
 await p.waitForTimeout(300);s.ende=await G(p);s.blobs=await p.evaluate(()=>[..._blobs]);s.max=Math.max(s.max,s.blobs.length);
 s.speichern=await speichern(p);s.b64=await p.evaluate(()=>document.getElementById('voll-8').textContent.replace(/\s+/g,''));
 erg.skript=s;await p.close();
 /* fremde Seite: nur bild */
 p=await seite(c,'minimal-light.html');await p.locator('.ausloeser').click();await p.waitForTimeout(500);
 erg.minimal=await G(p);erg.minimal.speichern=(await speichern(p)).name;await p.close();
 /* ohne JavaScript */
 const o=await b.newContext({javaScriptEnabled:false,viewport:{width:1200,height:820}});p=await o.newPage();
 await p.goto('file://'+d+'/raster-light.html');await p.click('#foto-2 a');
 const sicht=()=>p.evaluate(()=>[location.hash,[...document.querySelectorAll('.gross')].filter(g=>getComputedStyle(g).position==='fixed'&&g.getBoundingClientRect().height>0).map(g=>g.id)]);
 const oj=[await sicht()];await p.click('#gross-2 .gross-weiter');oj.push(await sicht());await p.click('#gross-3 .gross-zu');oj.push(await sicht());
 erg.ohneJs=oj;
 /* Bildvergleich: Beispielalbum (fotoalbum.py build) gegen die Fallseite */
 for(const [n,w,hh] of [['desktop',1200,820],['handy',390,760]])for(const t of ['light','dark'])for(const [art,url] of [['album','beispielalbum.html'],['component',`raster-${t}.html`]]){
   const x=await b.newContext({viewport:{width:w,height:hh},colorScheme:t});const q=await x.newPage();await q.goto('file://'+d+'/'+url);
   for(const k of [2,4,7]){const m=q.locator('.foto .mat').nth(k-1);await m.scrollIntoViewIfNeeded();await m.click();await q.mouse.move(0,0);
     await q.waitForTimeout(600);await q.screenshot({path:`${bilder}/${n}-${t}-${k}-${art}.png`});await q.keyboard.press('Escape');await q.waitForTimeout(250)}
   await x.close()}
 console.log(JSON.stringify(erg));await b.close();process.exit(0)})();
"""


def teil_browser(ordner: Path) -> None:
    print("Component im Browser (Playwright)")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        print("  – übersprungen: node mit Playwright nicht gefunden")
        return
    bilder = ordner / "vergleich"
    bilder.mkdir(exist_ok=True)
    js = ordner / "pruefen_browser.js"
    js.write_text(BROWSER_JS, encoding="utf-8")
    lauf = subprocess.run([node, str(js), str(ordner), str(bilder)], capture_output=True, text=True, timeout=300)
    try:
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        pruefe("Browser-Lauf", False, (lauf.stderr or lauf.stdout)[-400:])
        return
    r = erg["raster"]
    pruefe("keine JavaScript-Fehler", not erg["fehler"], "; ".join(erg["fehler"]))
    a = r["auf"]
    pruefe("Öffnen: Zähler, Unterschrift, Datum (format.js), Fokus auf Schließen, Seite festgehalten",
           a["offen"] and a["aktiv"] and a["zahl"] == "2 / 7" and a["unterschrift"] == "Leuchtturm"
           and a["datum"] == "13. Juli 2026" and a["fokus"] == "k-rund zu" and a["overflow"] == "hidden", str(a))
    pruefe("sofort die 1280er Vorschau, dann das große Bild", r["sofort"]["src"] != r["voll2"] and a["src"] == r["voll2"]
           and r["sofort"]["breite"] == a["breite"], f"{r['sofort']['breite']} / {a['breite']}")
    pruefe("Öffnen legt einen Eintrag im Verlauf an", r["verlauf"] == r["verlaufVorher"] + 1)
    pruefe("Einpassen: passt in die Bühne, Seitenverhältnis wie das Bild",
           a["breite"] <= a["buehneW"] + .5 and a["hoehe"] <= a["buehneH"] + .5
           and (abs(a["breite"] - a["buehneW"]) < 1 or abs(a["hoehe"] - a["buehneH"]) < 1)
           and abs(a["breite"] / a["hoehe"] - a["natW"] / a["natH"]) < .01, str(a))
    pruefe("Blättern per Knopf: Foto 3 ohne Unterschrift, mit Datum",
           r["weiter"]["zahl"] == "3 / 7" and r["weiter"]["unterschrift"] == "" and r["weiter"]["datum"] == "13. Juli 2026",
           str(r["weiter"]))
    pruefe("Blättern per Pfeiltasten", r["rechts"]["zahl"] == "4 / 7" and r["links"]["zahl"] == "3 / 7")
    pruefe("Blättern per Wischen, kurzes Wischen tut nichts",
           r["wischLinks"]["zahl"] == "4 / 7" and r["wischRechts"]["zahl"] == "3 / 7" and r["wischKurz"]["zahl"] == "3 / 7")
    pruefe("Tab bleibt in der Großansicht", r["tab"] == ["k-schwebend nav zurueck", "k-schwebend nav weiter",
                                                         "k-rund thema", "k-schwebend nav weiter"], str(r["tab"]))
    pruefe("Speichern: Dateiname und Inhalt des großen Bildes",
           r["speichern"]["name"] == "foto-3.jpg" and "base64," + r["speichern"]["inhalt"] == r["voll3"].split(";", 1)[1],
           r["speichern"]["name"])
    pruefe("Hell/Dunkel: album-thema ausgelöst, Symbol folgt data-theme",
           r["themaN"] == [1, "dark"] and r["themaNach"]["dunkel"] and not r["themaZurueck"]["dunkel"]
           and r["themaNach"]["thema"] == "flex", f"{r['themaN']}")
    e = r["esc"]
    pruefe("Esc schließt, Seite wieder scrollbar, Fokus zurück, Verlaufseintrag zurückgenommen",
           not e["offen"] and e["overflow"] == "" and e["fokus"] == "A#foto-2" and e["state"] == "null", str(e))
    pruefe("am Anfang: zurück aus, Pfeil links bleibt", r["erstes"]["zahl"] == "1 / 7" and r["erstes"]["zurueck"]
           and not r["erstes"]["weiter"])
    pruefe("Schließen per Knopf", not r["knopfZu"]["offen"] and r["knopfZu"]["fokus"] == "A#foto-1")
    l = r["letztes"]
    pruefe("am Ende: weiter aus, Pfeil rechts bleibt; kleines Bild nicht vergrößert",
           l["weiter"] and r["letztesRechts"]["zahl"] == "7 / 7" and l["breite"] == 360 and l["hoehe"] == 240, str(l))
    pruefe("Klick neben das Bild schließt", not r["neben"]["offen"])
    pruefe("Zurück-Taste schließt", not r["zurueckTaste"]["offen"] and r["zurueckTaste"]["overflow"] == "")
    z = r["zweites"]
    pruefe("Ereignis bei offener Großansicht ersetzt die Liste, ohne Verlaufseintrag, start begrenzt",
           z["zahl"] == "2 / 2" and z["unterschrift"] == "" and r["zweitesVerlauf"] == r["zweitesVorher"], str(z))
    pruefe("Attribut offen entfernen schließt", not r["attribut"]["offen"] and r["attribut"]["overflow"] == ""
           and r["attribut"]["state"] == "null")
    pruefe("mit JavaScript bleibt #gross-3 wirkungslos", r["hash"] == {"offen": False, "sichtbar": False}, str(r["hash"]))
    h = erg["handy"]
    pruefe("Handy: Blätterknöpfe unter dem Text, Bild passt", h["lage"] == {"unten": True, "links": True, "rechts": True}
           and h["breite"] <= h["buehneW"] + .5 and h["dunkel"], str(h["lage"]))
    s = erg["skript"]
    pruefe("Bilder aus <script>-Blöcken: höchstens 4 Blob-URLs, die aktuelle bleibt",
           s["max"] <= 4 and "voll-8" in s["blobs"] and s["ende"]["zahl"] == "8 / 8" and s["ende"]["src"].startswith("blob:"),
           f"max {s['max']}, {s['blobs']}")
    pruefe("Speichern aus <script>-Block", s["speichern"]["name"] == "tour-8.jpg" and s["speichern"]["inhalt"] == s["b64"],
           s["speichern"]["name"])
    m = erg["minimal"]
    pruefe("nur bild: eingepasst ohne Maße, foto.jpg, ohne thema kein Knopf",
           m["offen"] and m["breite"] > 0 and m["breite"] <= m["buehneW"] + .5 and m["hoehe"] <= m["buehneH"] + .5
           and abs(m["breite"] / m["hoehe"] - m["natW"] / m["natH"]) < .01 and m["speichern"] == "foto.jpg"
           and m["thema"] == "none" and m["datum"] == "" and m["zahl"] == "1 / 3", str(m))
    pruefe("ohne JavaScript: öffnen, blättern, schließen per Link (vorläufiges CSS der Testseite)",
           erg["ohneJs"] == [["#gross-2", ["gross-2"]], ["#gross-3", ["gross-3"]], ["#foto-3", []]], str(erg["ohneJs"]))
    from PIL import Image, ImageChops
    abweichend = []
    for alt in sorted(bilder.glob("*-album.png")):
        neu = alt.with_name(alt.name.replace("-album", "-component"))
        if ImageChops.difference(Image.open(alt).convert("RGB"), Image.open(neu).convert("RGB")).getbbox():
            abweichend.append(alt.name.replace("-album.png", ""))
    pruefe("Bildvergleich mit dem Beispielalbum: pixelgleich (Desktop, Handy, hell, dunkel)",
           not abweichend and len(list(bilder.glob("*-album.png"))) == 12, ", ".join(abweichend))


def main() -> None:
    if any(a not in ("--ohne-browser",) for a in sys.argv[1:]):
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        teil_python(ordner)
        if "--ohne-browser" not in sys.argv and not fehlgeschlagen:
            teil_browser(ordner)
    if fehlgeschlagen:
        print(f"\n{len(fehlgeschlagen)} Prüfung(en) fehlgeschlagen.")
        sys.exit(1)
    print("\nAlle Prüfungen bestanden.")


if __name__ == "__main__":
    main()
