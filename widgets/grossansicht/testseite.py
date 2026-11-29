#!/usr/bin/env python3
"""Testseite für <album-grossansicht> erzeugen (ARCHITEKTUR.md 7.1, GROSSANSICHT.md 15).

Aufruf:  python widgets/grossansicht/testseite.py <ausgabeordner>

Die Fallseiten schreiben die Grundansicht nach GRUNDANSICHT.md 5: Raster mit foto-k, vorschau-k und Link auf
#gross-k in <album-raster>, darunter <album-grossansicht> mit der Großansicht ohne JavaScript (fotoalbum.gross_figur,
dasselbe HTML wie im Album). Das Raster löst beim Klick auf ein Foto das Ereignis "album-grossansicht" aus; ein
kleiner Hörer für "album-thema" schaltet Hell/Dunkel um wie der Rumpf. Die Testfotos kommen aus erzeugen.foto()
(widgets/wanderung/testdaten/erzeugen.py) und werden mit fotoalbum.bild_verarbeiten verarbeitet, also mit denselben
Bytes wie im Album. Dazu kommt ein mit fotoalbum.py gebautes Album mit denselben Fotos (beispielalbum.html).
"""
from __future__ import annotations

import datetime as dt
import functools
import html
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "gemeinsam"))
import testseite as ts  # noqa: E402

fa = ts.fa
KOMPONENTEN = ["raster", "grossansicht"]

esc = html.escape


def erzeugen_modul():
    spec = importlib.util.spec_from_file_location("wanderung_erzeugen",
                                                  HIER.parent / "wanderung" / "testdaten" / "erzeugen.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def klein_foto(ordner: Path) -> Path:
    """Ein Foto, das kleiner ist als die Bühne: darf nicht vergrößert werden."""
    im = Image.new("RGB", (360, 240), (120, 130, 140))
    d = ImageDraw.Draw(im)
    d.rectangle((12, 12, 347, 227), outline=(255, 255, 255), width=3)
    d.text((28, 24), "klein", fill=(255, 255, 255), font_size=40)
    pfad = ordner / "klein.jpg"
    im.save(pfad, "JPEG", quality=85)
    return pfad


@functools.cache
def verarbeitet(ordner: str, datei: str) -> dict:
    return fa.bild_verarbeiten(Path(ordner) / datei, fa.DEFAULTS)


# Fotos der Fälle: datei, unterschrift, datum
LANG = ("Ein sehr langer Text unter dem Bild, der über mehrere Zeilen geht und zeigt, wie die Unterschrift "
        "in der Großansicht umbricht, ohne dass das Bild springt")
WORT = "Donaudampfschifffahrtsgesellschaftskapitänsmützenabzeichenherstellerinnung"
FAELLE = [
    {"name": "raster", "beschreibung": "Sechs Fotos (quer, hoch, quadratisch) und ein kleines, mit und ohne "
     "Unterschrift und Datum; aus dem Raster geöffnet.",
     "fotos": [("foto-1.jpg", "Am Hafen", dt.date(2026, 7, 12)), ("foto-2.jpg", "Leuchtturm", dt.date(2026, 7, 13)),
               ("foto-3.jpg", "", dt.date(2026, 7, 13)), ("foto-4.jpg", "Nur Unterschrift, kein Datum", None),
               ("foto-5.jpg", "", None), ("foto-6.jpg", "Abendlicht über dem Watt", dt.date(2026, 7, 14)),
               ("klein.jpg", "Kleines Bild: wird nicht vergrößert", dt.date(2026, 7, 15))]},
    {"name": "lang", "beschreibung": "Lange Unterschriften, sehr lange Wörter, viele Fotos.",
     "fotos": [(f"foto-{i}.jpg", [LANG, WORT, f"Foto {i}: {WORT} {WORT}"][i % 3], dt.date(2026, 8, i)) for i in range(1, 13)]},
    {"name": "einzeln", "beschreibung": "Ein einziges Foto: beide Blätterknöpfe aus, Zähler „1 / 1“.",
     "fotos": [("foto-2.jpg", "Das einzige Foto", dt.date(2026, 7, 12))]},
]


def grundansicht(fotos: list[dict]) -> tuple[str, str]:
    """Raster (GRUNDANSICHT 5.1) und Großansicht ohne JavaScript (5.2) für die Fotos der Galerie."""
    raster, gross = [], []
    n = len(fotos)
    for k, f in enumerate(fotos, 1):
        b = f["bild"]
        w, h = b["w"], b["h"]
        breite = 100 if w >= h else round(100 * w / h, 2)
        alt = f["unterschrift"] or f"Foto {k}"
        datum = f' data-datum="{f["datum"].isoformat()}"' if f["datum"] else ""
        cap = f'<figcaption>{esc(f["unterschrift"])}</figcaption>' if f["unterschrift"] else ""
        raster.append(
            f'<figure class="foto" id="foto-{k}" data-w="{w}" data-h="{h}"{datum} data-name="{esc(f["name"], quote=True)}">'
            f'<a class="mat" href="#gross-{k}"><img id="vorschau-{k}" style="width:{breite}%;aspect-ratio:{w}/{h}" '
            f'alt="{esc(alt, quote=True)}" loading="lazy" decoding="async" sizes="(max-width: 700px) 42vw, 300px" '
            f'srcset="data:image/jpeg;base64,{b["klein"]} {b["kw"]}w, data:image/jpeg;base64,{b["gross"]} {b["gw"]}w">'
            f'</a>{cap}</figure>')
        gross.append(fa.gross_figur(k, n, b, alt, f["unterschrift"], fa.datum_text(f["datum"]) if f["datum"] else ""))
    # display:contents, damit die Fotos Kinder des Rasters (<main class="raster">) bleiben
    return ('<album-raster style="display:contents">' + "\n".join(raster) + "</album-raster>",
            "<album-grossansicht thema>\n" + "\n".join(gross) + "\n</album-grossansicht>")


# Hörer für "album-thema", der wie der Rumpf umschaltet (ohne localStorage; die Fallseiten haben das JS des Rumpfs
# nicht), und Knöpfe, die das Ereignis mit festem detail auslösen (wie ein Widget außerhalb des Rasters).
HILFS_JS = r"""<script>
(function(){
document.addEventListener("album-thema",function(){
  var r=document.documentElement,t=r.getAttribute("data-theme");
  var dunkel=t?t==="dark":matchMedia("(prefers-color-scheme: dark)").matches;
  r.setAttribute("data-theme",dunkel?"light":"dark");
});
document.addEventListener("click",function(e){
  var k=e.target.closest&&e.target.closest("button[data-ereignis]");if(!k)return;
  k.dispatchEvent(new CustomEvent("album-grossansicht",{bubbles:true,composed:true,detail:JSON.parse(k.getAttribute("data-ereignis"))}));
});
})();
</script>"""


def knopf(text: str, detail: dict) -> str:
    """Knopf, der das Ereignis mit festem detail auslöst (wie ein Widget außerhalb des Rasters)."""
    return (f'<button type="button" class="ausloeser" data-ereignis="{esc(json.dumps(detail, ensure_ascii=False), quote=True)}">'
            f'{esc(text)}</button>')


KNOPF_CSS = """<style>.ausloeser{min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--muted);background:transparent;color:var(--fg);font:inherit;cursor:pointer}
.ausloeser-reihe{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:8px}</style>"""


def faelle(ordner: Path) -> list[dict]:
    o = str(ordner)
    ergebnis = []
    for fall in FAELLE:
        fotos = [{"bild": verarbeitet(o, d), "unterschrift": u, "datum": dat, "name": d} for d, u, dat in fall["fotos"]]
        raster, gross = grundansicht(fotos)
        ergebnis.append({"name": fall["name"], "beschreibung": fall["beschreibung"], "inhalt": raster,
                         "widget_daten": {}, "bloecke": [gross, HILFS_JS]})

    # Bilder nur in <script>-Blöcken, wie die Fotos einer Wanderung außerhalb der Galerie (GRUNDANSICHT 4)
    bloecke, bilder = [], []
    for k in range(1, 9):
        b = verarbeitet(o, f"foto-{k}.jpg")
        bloecke += [fa.eingebettet(f"vorschau-{k}", b["gross"]), fa.eingebettet(f"voll-{k}", b["voll"])]
        eintrag = {"bild": f"voll-{k}", "vorschau": f"vorschau-{k}", "breite": b["w"], "hoehe": b["h"],
                   "name": f"tour-{k}.jpg", "unterschrift": f"Foto {k} der Tour"}
        if k % 2:
            eintrag["datum"] = f"2026-08-0{(k + 1) // 2}"
        bilder.append(eintrag)
    knoepfe = "".join(knopf(f"Bild {k + 1} öffnen", {"bilder": bilder, "start": k}) for k in range(8))
    ergebnis.append({"name": "skript", "beschreibung": "Acht Bilder nur in <script>-Blöcken (wie Fotos einer "
                     "Wanderung), geöffnet per Knopf: höchstens 4 Blob-URLs.",
                     "inhalt": f'<div class="ausloeser-reihe">{knoepfe}</div>',
                     "widget_daten": {}, "bloecke": [KNOPF_CSS, "<album-grossansicht thema></album-grossansicht>",
                                                     HILFS_JS] + bloecke})

    # Fremde Seite: Ereignis nur mit "bild", leeres Element ohne "thema"
    bloecke = [fa.eingebettet(f"voll-{k}", verarbeitet(o, f"foto-{k}.jpg")["voll"]) for k in (1, 2, 3)]
    minimal = knopf("Großansicht öffnen", {"bilder": [{"bild": "voll-1"}, {"bild": "voll-2"}, {"bild": "voll-3"}],
                                           "start": 0})
    ergebnis.append({"name": "minimal", "beschreibung": "Ereignis nur mit „bild“ (fremde Seite): Einpassen ohne Maße, "
                     "Speichern als foto.jpg, ohne Attribut „thema“ kein Hell/Dunkel-Knopf.",
                     "inhalt": f'<div class="ausloeser-reihe">{minimal}</div>',
                     "widget_daten": {}, "bloecke": [KNOPF_CSS, "<album-grossansicht></album-grossansicht>",
                                                     HILFS_JS] + bloecke})
    return ergebnis


def testfotos(ordner: Path) -> None:
    erz = erzeugen_modul()
    for k in range(1, 13):
        erz.foto(ordner, k)
    klein_foto(ordner)


def beispielalbum(ordner: Path, ausgabe: Path) -> None:
    """Album mit den Fotos des Falls 'raster', gebaut mit fotoalbum.py (zum Vergleich mit den Fallseiten)."""
    zeilen = ['titel = "Beispielalbum Großansicht"', 'untertitel = "Synthetische Testdaten"', ""]
    for d, u, dat in FAELLE[0]["fotos"]:
        zeilen += ["[[bild]]", f"datei = {fa.toml_str(d)}"]
        if u:
            zeilen.append(f"unterschrift = {fa.toml_str(u)}")
        if dat:
            zeilen.append(f"datum = {dat.isoformat()}")
        zeilen.append("")
    (ordner / "album.toml").write_text("\n".join(zeilen), encoding="utf-8")
    subprocess.run([sys.executable, str(fa.__file__), "build", str(ordner), "-o", str(ausgabe)], check=True,
                   env={**os.environ, "HOME": str(ordner)}, stdout=subprocess.DEVNULL)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ausgabe = Path(sys.argv[1])
    ausgabe.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        testfotos(ordner)
        alle = faelle(ordner)
        beispielalbum(ordner, ausgabe / "beispielalbum.html")
    index = ts.schreiben(
        ausgabe, "Testseite: Großansicht",
        "Großansicht als Web Component. Die Fallseiten schreiben die Grundansicht nach GRUNDANSICHT.md 5; "
        "<album-raster> öffnet die Großansicht per Ereignis. Ohne JavaScript öffnet ein Klick die "
        "einfache Großansicht per :target.",
        alle, KOMPONENTEN,
        extra_links='<p><a href="beispielalbum.html">Beispielalbum</a> (mit fotoalbum.py gebaut)</p>')
    print(f"Testseite: {index}")


if __name__ == "__main__":
    main()
