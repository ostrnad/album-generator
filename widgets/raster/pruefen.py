#!/usr/bin/env python3
"""Prüfungen für Galerie, Raster und Großansicht ohne JavaScript (RASTER.md 16).

Aufruf:  python widgets/raster/pruefen.py [--ohne-browser]

Teil 1 (immer, nur Python): alle Fehler von [galerie] (RASTER.md 3.2), Hinweis auf nicht verwiesene Bilder (3.3),
Bau der Testfälle aus testdaten/faelle.toml: Reihenfolge, Unterschriften, Fuß, ids und Attribute (4.2, 5.1),
Großansicht ohne JavaScript (5.2), jedes Bild genau einmal in der Datei; Album ohne [galerie] wie bisher;
die init-Ausgabe mit eingeschaltetem Beispiel und das Beispiel aus README.md.
Teil 2 (wenn `node` mit Playwright da ist): im Browser mit JavaScript das Ereignis album-grossansicht und die
Großansicht (Zähler, Blättern über das Panorama hinweg, Speichern, Schließen), ohne JavaScript öffnen, blättern,
erstes und letztes Foto, Schließen, Laden mit #gross-k; mit JavaScript lädt keines der großen Bilder der
Großansicht ohne JavaScript (lazy).

Ende mit Exit-Code 1, sobald eine Prüfung fehlschlägt. Es geht nichts ins Internet.
"""
from __future__ import annotations

import contextlib
import collections
import importlib.util
import io
import json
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

_spec = importlib.util.spec_from_file_location("raster_testseite", HIER / "testseite.py")
ts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ts)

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


def eintraege(*namen: str) -> list[dict]:
    """[[bild]]-Einträge, wie cmd_build sie für galerie_lesen vorbereitet."""
    return [{"datei": n, "unterschrift": f"U {n}"} for n in namen]


def galerie(bilder, *namen, roh=None) -> tuple:
    return still(fa.galerie_lesen, {"galerie": roh if roh is not None else {"bilder": bilder}},
                 eintraege(*(namen or ("a.jpg", "b.jpg", "c.jpg"))))


def figuren(seite: str) -> list[dict]:
    """Die Fotos des Rasters mit ihren Attributen."""
    ergebnis = []
    for m in re.finditer(r'<figure class="foto"([^>]*)>(.*?)</figure>', seite, flags=re.S):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        cap = re.search(r"<figcaption>(.*?)</figcaption>", m.group(2))
        img = re.search(r"<img([^>]*)>", m.group(2)).group(1)
        ergebnis.append({**attr, "cap": cap.group(1) if cap else None, "href": re.search(r'href="([^"]*)"', m.group(2)).group(1),
                         "img_id": re.search(r'id="([^"]*)"', img).group(1), "alt": re.search(r'alt="([^"]*)"', img).group(1),
                         "src": ' src="' in img})
    return ergebnis


def grosse(seite: str) -> list[dict]:
    """Die Elemente der Großansicht ohne JavaScript."""
    teil = re.split(r"<album-grossansicht[^>]*>", seite, maxsplit=1)[1].split("</album-grossansicht>", 1)[0]
    ergebnis = []
    for m in re.finditer(r'<div class="gross" id="(gross-\d+)">(.*?)<p class="gross-text">(.*?)</p></div>', teil, flags=re.S):
        z = re.search(r'gross-zurueck" href="#([^"]+)"', m.group(2))
        w = re.search(r'gross-weiter" href="#([^"]+)"', m.group(2))
        u = re.search(r'gross-unterschrift">(.*?)</span>', m.group(3))
        d = re.search(r'gross-datum">(.*?)</span>', m.group(3))
        ergebnis.append({"id": m.group(1), "zu": re.search(r'gross-zu" href="#([^"]+)"', m.group(2)).group(1),
                         "zurueck": z and z.group(1), "weiter": w and w.group(1),
                         "voll": re.search(r'<img id="([^"]+)" loading="lazy"', m.group(2)).group(1),
                         "unterschrift": u and u.group(1), "datum": d and d.group(1)})
    return ergebnis


def bilddaten(seite: str) -> list[str]:
    """Alle eingebetteten JPEG-Inhalte der Seite (data-URIs und <script>-Blöcke)."""
    return (re.findall(r"data:image/jpeg;base64,([A-Za-z0-9+/=]+)", seite)
            + re.findall(r'<script type="application/octet-stream" data-typ="image/jpeg" id="[^"]+">([^<]+)</script>', seite))


# ── Teil 1: [galerie] und Bau ──

def teil_python(ordner: Path) -> None:
    print("[galerie]: Fehler und Auswertung")
    faelle = {
        "galerie keine Tabelle": ((None,), {"roh": ["a.jpg"]}, "'galerie' muss eine Tabelle sein"),
        "unbekannter Schlüssel": ((None,), {"roh": {"bilder": ["a.jpg"], "titel": "x"}}, "unbekannter Schlüssel 'titel'"),
        "bilder fehlt": ((None,), {"roh": {}}, "'bilder' fehlt oder ist leer"),
        "bilder leer": (([],), {}, "'bilder' fehlt oder ist leer"),
        "bilder kein Array": (("a.jpg",), {}, "'bilder' fehlt oder ist leer"),
        "Eintrag ist eine Zahl": (([1],), {}, "Eintrag 1: erwartet einen Dateinamen"),
        "Eintrag ist leerer Text": ((["a.jpg", ""],), {}, "Eintrag 2: erwartet einen Dateinamen"),
        "Tabelle ohne bild": (([{"unterschrift": "x"}],), {}, "Eintrag 1: 'bild' fehlt"),
        "unbekannter Schlüssel am Eintrag": (([{"bild": "a.jpg", "datum": "x"}],), {}, "unbekannter Schlüssel 'datum'. Erlaubt: bild, unterschrift"),
        "bild kein Text": (([{"bild": 3}],), {}, "'bild' muss Text sein"),
        "unterschrift kein Text": (([{"bild": "a.jpg", "unterschrift": 5}],), {}, "'unterschrift' muss Text sein"),
        "unbekannte Datei": ((["a.jpg", "x.jpg"],), {}, "Eintrag 2: 'x.jpg' gibt es in keinem [[bild]]"),
        "andere Schreibweise": ((["A.jpg"],), {}, "'A.jpg' gibt es in keinem [[bild]]"),
        "zweimal in bilder": ((["a.jpg", "b.jpg", {"bild": "a.jpg"}],), {}, "'a.jpg' steht zweimal in 'bilder' (Eintrag 1 und 3)"),
    }
    for name, (args, kw, erwartet) in faelle.items():
        _, f = galerie(*args, **kw)
        pruefe(f"Fehler: {name}", bool(f) and erwartet in f, f or "kein Fehler")
    _, f = galerie(["b.jpg"], "a.jpg", "b.jpg", "c.jpg", "b.jpg")
    pruefe("Fehler: dieselbe datei mehrfach in [[bild]], mit Verweis",
           bool(f) and "'b.jpg' steht mehrfach als 'datei' in [[bild]] (Bild 2 und 4)" in f, f or "kein Fehler")
    (g, uebrig), f = galerie(["a.jpg"], "a.jpg", "b.jpg", "b.jpg")
    pruefe("dieselbe datei mehrfach ohne Verweis ist erlaubt", f is None and [e["datei"] for e in uebrig] == ["b.jpg", "b.jpg"])
    (g, uebrig), f = galerie([" c.jpg ", {"bild": "a.jpg", "unterschrift": " Neu "}, {"bild": "b.jpg", "unterschrift": ""}])
    pruefe("Reihenfolge und Unterschriften (am Eintrag, auch leer, sonst am Bild)",
           f is None and [(x["bild"]["datei"], x["unterschrift"]) for x in g] == [("c.jpg", "U c.jpg"), ("a.jpg", "Neu"), ("b.jpg", "")]
           and uebrig == [], str(g))
    (g, uebrig), f = still(fa.galerie_lesen, {}, eintraege("a.jpg", "b.jpg", "a.jpg"))
    pruefe("ohne [galerie]: alle [[bild]] in Dateireihenfolge, auch doppelte",
           f is None and [x["bild"]["datei"] for x in g] == ["a.jpg", "b.jpg", "a.jpg"] and not uebrig)

    print("Bau der Testfälle")
    ts.testfotos(ordner)
    alle = {f["name"]: f for f in ts.faelle_lesen()}
    seiten = {}
    for name, fall in alle.items():
        lauf = ts.bauen(ordner, ts.album_toml(fall), ordner / f"{name}.html")
        pruefe(f"{name}: baut", lauf.returncode == 0, lauf.stderr[-300:])
        seiten[name] = (ordner / f"{name}.html").read_text(encoding="utf-8") if lauf.returncode == 0 else ""
        seiten[name + ":aus"] = lauf.stdout
    for name, seite in seiten.items():
        if ":" in name or not seite:
            continue
        fall = alle[name]
        fotos = [b for b in fall["bild"] if not b.get("panorama")]
        panos = [b for b in fall["bild"] if b.get("panorama")]
        if "galerie" in fall:
            verwiesen = [x if isinstance(x, str) else x["bild"] for x in fall["galerie"]]
            fotos = [next(b for b in fall["bild"] if b["datei"] == v) for v in verwiesen]
        daten = bilddaten(seite)
        doppelt = [k for k, n in collections.Counter(daten).items() if n > 1]
        pruefe(f"{name}: jedes Bild genau einmal (3 je Foto, 2 je Panorama)",
               not doppelt and len(daten) == 3 * len(fotos) + 2 * len(panos), f"{len(daten)} Inhalte, {len(doppelt)} doppelt")
        figs, gr = figuren(seite), grosse(seite)
        n = len(figs)
        pruefe(f"{name}: ids, Link und Attribute je Foto",
               n == len(fotos) and all(f["id"] == f"foto-{k}" and f["href"] == f"#gross-{k}" and f["img_id"] == f"vorschau-{k}"
                                       and not f["src"] and "data-i" not in f and "data-date" not in f
                                       for k, f in enumerate(figs, 1)), str(figs[:1]))
        pruefe(f"{name}: Großansicht ohne JavaScript je Foto, erstes ohne „zurück“, letztes ohne „weiter“",
               [x["id"] for x in gr] == [f"gross-{k}" for k in range(1, n + 1)]
               and all(x["voll"] == f"voll-{k}" and x["zu"] == f"foto-{k}"
                       and x["zurueck"] == (f"gross-{k - 1}" if k > 1 else None)
                       and x["weiter"] == (f"gross-{k + 1}" if k < n else None) for k, x in enumerate(gr, 1)), str(gr))
        pruefe(f"{name}: Unterschrift in Raster und Großansicht gleich",
               all(f["cap"] == x["unterschrift"] for f, x in zip(figs, gr)))
        pruefe(f"{name}: Fuß zählt die Galerie samt Panoramen",
               f"<footer>{len(fotos) + len(panos)} Foto{'' if len(fotos) + len(panos) == 1 else 's'}</footer>" in seite)
        pruefe(f"{name}: Raster und Großansicht umschlossen, Raster-Component eingebunden",
               "<album-raster><main class=\"raster\">" in seite and 'customElements.define("album-raster"' in seite
               and 'window.AlbumFormat' in seite and 'id="voll-' not in seite.split("<album-grossansicht")[0])

    g = figuren(seiten["galerie"])
    pruefe("galerie: Reihenfolge, Unterschrift aus der Galerie und leer",
           [f["data-name"] for f in g] == ["foto-3.jpg", "foto-1.jpg", "foto-5.jpg", "foto-2.jpg"]
           and [f["cap"] for f in g] == ["Unterschrift am Bild 3", "Unterschrift aus der Galerie", None, "Unterschrift am Bild 2"]
           and g[2]["alt"] == "Foto 3", str(g))
    pruefe("galerie: Hinweis auf das nicht verwiesene Bild",
           "Hinweis: 1 Bild steht weder in [galerie] noch in einer Wanderung und wird nicht eingebettet: foto-4.jpg" in seiten["galerie:aus"]
           and "Verarbeite 4 Bilder" in seiten["galerie:aus"], seiten["galerie:aus"][:300])
    pruefe("beispiel: kein Hinweis ohne [galerie]", "Hinweis" not in seiten["beispiel:aus"])
    b = figuren(seiten["beispiel"])
    pruefe("beispiel: Datum als ISO-Text, Dateiname, Maße", b[0].get("data-datum") == "2026-07-12"
           and b[0]["data-name"] == "foto-1.jpg" and b[0]["data-w"] == "1200" and b[0]["data-h"] == "800"
           and "data-datum" not in b[5], str(b[0]))
    gb = grosse(seiten["beispiel"])
    pruefe("beispiel: Datum der Großansicht ohne JavaScript formatiert", gb[0]["datum"] == "12. Juli 2026" and gb[5]["datum"] is None)
    o, og = figuren(seiten["ohne-text"]), grosse(seiten["ohne-text"])
    pruefe("ohne-text: alt „Foto k“, keine Unterschrift, kein Datum",
           [f["alt"] for f in o] == ["Foto 1", "Foto 2", "Foto 3", "Foto 4"] and all(f["cap"] is None and "data-datum" not in f for f in o)
           and all(x["unterschrift"] is None and x["datum"] is None for x in og))
    p = seiten["mit-panorama"]
    pruefe("mit-panorama: Panorama ohne Link und ohne gross-k, k zählt nur Fotos",
           '<figure class="pano">' in p and 'id="pano-1"' in p
           and [f["data-name"] for f in figuren(p)] == ["foto-1.jpg", "foto-2.jpg", "foto-3.jpg", "foto-4.jpg"]
           and grosse(p)[1]["weiter"] == "gross-3" and "href" not in p.split('<figure class="pano">')[1].split("</figure>")[0])

    print("init und README")
    init = ordner / "init"
    init.mkdir()
    for n in (1, 2, 3):
        shutil.copy(ordner / f"foto-{n}.jpg", init)
    lauf = subprocess.run([sys.executable, str(REPO / "fotoalbum.py"), "init", str(init)], capture_output=True, text=True)
    text = (init / "album.toml").read_text(encoding="utf-8")
    pruefe("init schreibt keine [galerie], nur ein Beispiel", lauf.returncode == 0 and "\n[galerie]" not in text
           and "# [galerie]" in text)
    text = re.sub(r"^# (\[galerie\]|bilder = \[|\]$)", r"\1", text, flags=re.M).replace("\n#   ", "\n  ")
    (init / "album.toml").write_text(text, encoding="utf-8")
    lauf = subprocess.run([sys.executable, str(REPO / "fotoalbum.py"), "build", str(init)], capture_output=True, text=True)
    pruefe("init-Beispiel eingeschaltet baut, foto-3 nicht eingebettet",
           lauf.returncode == 0 and "nicht eingebettet: foto-3.jpg" in lauf.stdout, lauf.stdout + lauf.stderr)
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    block = re.search(r"```toml\n(.*?)```", readme, flags=re.S).group(1)
    cfg = tomllib.loads(block)
    namen = [str(b["datei"]) for b in cfg["bild"]]
    (g, _), f = still(fa.galerie_lesen, cfg, eintraege(*namen))
    pruefe("README-Beispiel: [galerie] gültig", f is None and len(g) == len(cfg["galerie"]["bilder"]), f or "")


# ── Teil 2: Browser ──

BROWSER_JS = r"""
const {chromium}=require('playwright');
(async()=>{
const [,,panoDatei,einesDatei]=process.argv,erg={fehler:[]};
const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
/* sichtbar = hat eine Box; im Shadow-Host ohne <slot> hat der Inhalt keine, obwohl getComputedStyle anderes meldet */
async function sichtbar(p){return p.evaluate(()=>[...document.querySelectorAll('.gross')].filter(g=>g.getClientRects().length>0).map(g=>g.id))}
async function geladen(p,id){return p.evaluate(i=>{const x=document.getElementById(i);return x.complete&&x.naturalWidth>0},id)}
for(const [name,vp] of [["desktop",{width:1200,height:820}],["handy",{width:390,height:844}]]){
  // mit JavaScript
  let c=await b.newContext({viewport:vp,acceptDownloads:true}),p=await c.newPage(),r={};
  p.on('pageerror',e=>erg.fehler.push(name+": "+e));
  await p.goto('file://'+panoDatei);
  await p.evaluate(()=>{window._d=[];document.addEventListener('album-grossansicht',e=>window._d.push({detail:e.detail,von:e.target.className}))});
  await p.locator('figure.foto a.mat').nth(1).click();await p.waitForTimeout(400);
  r.ereignis=await p.evaluate(()=>window._d);
  r.hash=await p.evaluate(()=>location.hash);
  r.offen=await p.evaluate(()=>document.querySelector('album-grossansicht').hasAttribute('offen'));
  r.zahl=await p.textContent('album-grossansicht .lb-zahl');r.datum=await p.textContent('album-grossansicht .lb-datum');
  r.aktiv=await p.evaluate(()=>document.querySelector('album-raster').hasAttribute('aktiv'));
  await p.click('album-grossansicht .weiter');await p.waitForTimeout(300);
  r.zahl2=await p.textContent('album-grossansicht .lb-zahl');r.text2=await p.textContent('album-grossansicht .lb-unterschrift');
  r.bild2=await p.evaluate(()=>{const i=document.querySelector('album-grossansicht').shadowRoot.querySelector('.lb-mat img');return i.src===document.getElementById('voll-3').src&&i.naturalWidth===1000});
  const [dl]=await Promise.all([p.waitForEvent('download'),p.click('album-grossansicht .speichern')]);
  r.speichern=dl.suggestedFilename();
  await p.click('album-grossansicht .zu');await p.waitForTimeout(200);
  r.zu=await p.evaluate(()=>!document.querySelector('album-grossansicht').hasAttribute('offen'));
  r.grossMitJs=await sichtbar(p);
  r.lazyMitJs=await p.evaluate(()=>[...document.querySelectorAll('.gross img')].filter(i=>i.complete&&i.naturalWidth>0).length);
  await p.goto('file://'+panoDatei+'#gross-3');await p.waitForTimeout(300);
  r.adresseMitJs=await sichtbar(p);
  erg[name]=r;await c.close();
  // ohne JavaScript
  c=await b.newContext({viewport:vp,javaScriptEnabled:false});p=await c.newPage();r={};
  await p.goto('file://'+panoDatei);
  r.vorher=await sichtbar(p);
  await p.locator('figure.foto a.mat').nth(1).click();await p.waitForTimeout(400);
  r.auf=await sichtbar(p);r.hash=await p.evaluate(()=>location.hash);
  r.voll2=await geladen(p,'voll-2');r.voll4=await geladen(p,'voll-4');
  r.mass=await p.evaluate(()=>{const i=document.getElementById('voll-2').getBoundingClientRect();return [i.right<=innerWidth,i.bottom<=innerHeight,i.width>50]});
  await p.click('#gross-2 .gross-weiter');await p.waitForTimeout(200);
  r.weiter=await sichtbar(p);r.text=await p.textContent('#gross-3 .gross-unterschrift');
  await p.click('#gross-3 .gross-weiter');await p.waitForTimeout(200);
  r.letztes=await sichtbar(p);r.letztesWeiter=await p.locator('#gross-4 .gross-weiter').count();
  for(const k of [4,3,2])await p.click(`#gross-${k} .gross-zurueck`);
  r.erstes=await sichtbar(p);r.erstesZurueck=await p.locator('#gross-1 .gross-zurueck').count();
  await p.click('#gross-1 .gross-zu');await p.waitForTimeout(200);
  r.zu=await sichtbar(p);r.zuHash=await p.evaluate(()=>location.hash);
  await p.goto('file://'+panoDatei+'#gross-4');await p.waitForTimeout(500);
  r.adresse=await sichtbar(p);r.adresseBild=await geladen(p,'voll-4');
  await p.goto('file://'+einesDatei);await p.click('figure.foto a.mat');await p.waitForTimeout(200);
  r.eines=[await sichtbar(p),await p.locator('#gross-1 .nav').count()];
  erg[name+"OhneJs"]=r;await c.close();
}
await b.close();console.log(JSON.stringify(erg));
})().catch(e=>{console.log(JSON.stringify({abbruch:String(e)}))});
"""


def teil_browser(ordner: Path) -> None:
    print("Im Browser (Playwright)")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        print("  – übersprungen: node mit Playwright nicht gefunden")
        return
    js = ordner / "pruefen_browser.js"
    js.write_text(BROWSER_JS, encoding="utf-8")
    lauf = subprocess.run([node, str(js), str(ordner / "mit-panorama.html"), str(ordner / "eines.html")],
                          capture_output=True, text=True, timeout=180)
    try:
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        pruefe("Browser-Lauf", False, (lauf.stderr or lauf.stdout)[-400:])
        return
    if "abbruch" in erg:
        pruefe("Browser-Lauf", False, erg["abbruch"][:400])
        return
    pruefe("keine JavaScript-Fehler", not erg["fehler"], "; ".join(erg["fehler"]))
    for name in ("desktop", "handy"):
        r = erg[name]
        e = r["ereignis"]
        d = e[0]["detail"] if len(e) == 1 else {}
        pruefe(f"{name}: Klick löst album-grossansicht am Link aus, detail nach GRUNDANSICHT 7.1",
               len(e) == 1 and e[0]["von"] == "mat" and d.get("start") == 1 and len(d.get("bilder", [])) == 4
               and d["bilder"][1] == {"bild": "voll-2", "vorschau": "vorschau-2", "unterschrift": "Direkt vor dem Panorama",
                                      "datum": "2026-07-12", "name": "foto-2.jpg", "breite": 800, "hoehe": 1200}, str(e)[:400])
        pruefe(f"{name}: Großansicht offen, kein Sprung zum Anker, Zähler und Datum",
               r["aktiv"] and r["offen"] and r["hash"] == "" and r["zahl"] == "2 / 4" and r["datum"] == "12. Juli 2026", str(r))
        pruefe(f"{name}: Blättern überspringt das Panorama, großes Bild geladen",
               r["zahl2"] == "3 / 4" and r["text2"] == "Direkt nach dem Panorama" and r["bild2"], str(r))
        pruefe(f"{name}: Speichern liefert den Dateinamen, Schließen", r["speichern"] == "foto-3.jpg" and r["zu"], str(r))
        pruefe(f"{name}: mit JavaScript bleibt die Großansicht ohne JavaScript unsichtbar, auch mit #gross-3",
               r["grossMitJs"] == [] and r["adresseMitJs"] == [], str(r))
        o = erg[name + "OhneJs"]
        pruefe(f"{name} ohne JavaScript: Klick öffnet gross-2, Bild passt ins Fenster",
               o["vorher"] == [] and o["auf"] == ["gross-2"] and o["hash"] == "#gross-2" and o["voll2"] and all(o["mass"]), str(o))
        pruefe(f"{name}: mit JavaScript lädt keines der großen Bilder der Großansicht ohne JavaScript (lazy)",
               r["lazyMitJs"] == 0, str(r["lazyMitJs"]))
        # Ohne JavaScript lädt der Browser auch lazy-Bilder sofort (HTML-Standard: Lazy Loading nur mit Scripting);
        # das ist kein Fehler, sondern ein Befund (RASTER.md 14).
        print(f"  · {name} ohne JavaScript: nicht geöffnetes großes Bild geladen: {'ja' if o['voll4'] else 'nein'}")
        pruefe(f"{name} ohne JavaScript: weiter überspringt das Panorama, letztes ohne „weiter“",
               o["weiter"] == ["gross-3"] and o["text"] == "Direkt nach dem Panorama" and o["letztes"] == ["gross-4"]
               and o["letztesWeiter"] == 0, str(o))
        pruefe(f"{name} ohne JavaScript: zurück bis zum ersten, dort ohne „zurück“; Schließen zu #foto-1",
               o["erstes"] == ["gross-1"] and o["erstesZurueck"] == 0 and o["zu"] == [] and o["zuHash"] == "#foto-1", str(o))
        pruefe(f"{name} ohne JavaScript: Laden mit #gross-4 zeigt das Bild", o["adresse"] == ["gross-4"] and o["adresseBild"], str(o))
        pruefe(f"{name} ohne JavaScript: ein einziges Foto ohne Blätterknöpfe", o["eines"] == [["gross-1"], 0], str(o))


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
