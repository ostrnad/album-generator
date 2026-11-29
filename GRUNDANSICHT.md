# GRUNDANSICHT – Fotoraster, Großansicht und Galerie

**Stand: umgesetzt.** B in Version 1.10 ([RASTER.md](RASTER.md)), A als Component ([GROSSANSICHT.md](GROSSANSICHT.md)),
C (Anschluss) in Version 1.11, siehe Abschnitt 13. Dieses Dokument ist die gemeinsame Grundlage für drei Vorhaben,
die zum Teil parallel laufen sollen (Abschnitt 9):

- **A – Großansicht** als Web Component `<album-grossansicht>` (`widgets/grossansicht/`),
- **B – Galerie und Raster:** die Tabelle `[galerie]` (SPEC 9.6), das neue HTML der Grundansicht samt
  Großansicht ohne JavaScript (ARCHITEKTUR 3.1) und das Raster als Web Component `<album-raster>`
  (`widgets/raster/`),
- **C – Anschluss:** die Großansicht im Album einbinden und das alte Großansicht-Skript entfernen.

Es legt nur fest, was A und B gemeinsam brauchen: die Bilder und ihre `id`s, das HTML der Grundansicht, die
Großansicht ohne JavaScript und die Ereignisse. Wie die beiden Components im Einzelnen aussehen und sich
bedienen lassen, beschreiben ihre eigenen Dokumente (`GROSSANSICHT.md`, `RASTER.md`), wie bei den anderen
Widgets.

Grundlagen: [ARCHITEKTUR.md](ARCHITEKTUR.md) (vor allem 2, 3.1, 3.3, 3.4, 8.10), [SPEC.md](SPEC.md) 6.1, 6.3
und 9.6, [DESIGN.md](DESIGN.md).

## 1. Ausgangslage

Heute (Version 1.9) schreibt der Bau jedes Foto als `<figure class="foto" data-i data-w data-h data-name
data-date>` mit einem `<img srcset>` (480er und 1280er Vorschau) ins Raster. Das große Bild (4000 px) steht in
`<script type="text/plain" id="voll-N">`. Die Großansicht ist festes HTML in `TEMPLATE` (`.lb`) plus Skript in
`JS`; sie liest Unterschrift, Datum und Dateiname aus den `<figure>`-Attributen. Ohne JavaScript gibt es keine
Großansicht. Das Raster zeigt alle `[[bild]]` in Dateireihenfolge.

## 2. Begriffe

| Begriff | Bedeutung |
|---|---|
| Galerie | die Fotos im Raster, in ihrer Reihenfolge; ohne `[galerie]` alle `[[bild]]` (SPEC 9.6) |
| Foto | ein `[[bild]]`, das kein Panorama ist |
| Bildnummer k | laufende Nummer eines eingebetteten Fotos, ab 1 (Abschnitt 4) |
| Grundansicht | das HTML, das der Bau für die Ansicht ohne JavaScript schreibt: Kopf, Hinweis, Raster, Großansicht ohne JavaScript, Fuß (ARCHITEKTUR 2) |
| Großansicht ohne JavaScript | die einfache Großansicht per CSS `:target` (ARCHITEKTUR 3.1) |

## 3. Die Galerie: `[galerie]`

Wie in SPEC 9.6 entschieden; hier nur, was für A und B zählt.

```toml
[galerie]
bilder = [
  "IMG_1300.jpg",
  { bild = "IMG_1234.jpg", unterschrift = "Andere Unterschrift im Raster" },
]
```

- **Fehlt `[galerie]`**, ist die Galerie jedes `[[bild]]` in Dateireihenfolge, wie bisher (G6).
- **Inhalt und Reihenfolge** des Rasters stehen in `bilder`. Panoramen dürfen darin stehen; sie erscheinen im
  Raster wie bisher (PANORAMA 5).
- **Unterschrift:** die am Eintrag, sonst die des `[[bild]]`. Sie gilt im Raster und in der Großansicht, wenn
  diese aus dem Raster geöffnet wird.
- **Fuß „N Fotos"** zählt die Galerie samt Panoramen (wie heute).
- **Fehler:** Verweis auf eine Datei, die es in `[[bild]]` nicht gibt; dasselbe Bild zweimal in `bilder`;
  unbekannter Schlüssel in `[galerie]` oder an einem Eintrag; `bilder` fehlt oder ist leer; dieselbe `datei`
  mehrfach in `[[bild]]`, wenn ein Verweis darauf zeigt (SPEC 9.6).
- **Warnung:** Ein `[[bild]]`, auf das nichts verweist, wird nicht verarbeitet und nicht eingebettet. Bis die
  Wanderung angeschlossen ist, verweist nur `[galerie]` auf Bilder.
- **`init`** schreibt keine `[galerie]`, nur ein auskommentiertes Beispiel mit Erklärung (AGENTS.md Regel 8).

## 4. Bilder und `id`s

Jedes Foto wird einmal verarbeitet und einmal eingebettet (SPEC 9.6), in drei Größen wie heute (SPEC 5):
480er und 1280er Vorschau, großes Bild bis 4000 px.

- **Bildnummer k:** zuerst die Fotos der Galerie in ihrer Reihenfolge (1 … n), danach Fotos, die nur ein
  anderes Widget braucht (n + 1 …), in Dateireihenfolge. Panoramen zählen nicht mit; sie behalten `pano-N`
  (PANORAMA 4.2). Damit ist k für ein Foto der Galerie gleich seiner Stelle unter den Fotos des Rasters.
- **`id`s** nach dem Muster `<art>-<nummer>` (ARCHITEKTUR 8.10):

  | `id` | was | Foto der Galerie | Foto außerhalb der Galerie |
  |---|---|---|---|
  | `foto-k` | `<figure>` im Raster | ja | – |
  | `vorschau-k` | Vorschau | `<img>` im Raster mit `srcset` (480er und 1280er) | `<script>`-Block mit der 1280er |
  | `gross-k` | Element der Großansicht ohne JavaScript | ja | – |
  | `voll-k` | großes Bild | `<img loading="lazy">` in `gross-k` | `<script>`-Block |

- `<script>`-Blöcke wie ARCHITEKTUR 8.10: `type="application/octet-stream"`, `data-typ="image/jpeg"`, Base64.
  Auflösen per `AlbumEinbettung.bildUrl(id)`, egal ob `<img>` oder `<script>`.
- Das große Bild steht nicht mehr in `<script type="text/plain">`, sondern als `<img>` in der Großansicht ohne
  JavaScript (ARCHITEKTUR 3.4). Es ist also nicht doppelt in der Datei.

## 5. HTML der Grundansicht

### 5.1 Raster

```html
<album-raster>
<main class="raster">
  <figure class="foto" id="foto-3" data-w="4000" data-h="3000" data-datum="2026-07-12" data-name="IMG_1234.jpg">
    <a class="mat" href="#gross-3"><img id="vorschau-3" alt="…" srcset="… 480w, … 1280w" sizes="…" src="…"></a>
    <figcaption>Unterschrift</figcaption>
  </figure>
  <figure class="pano">… <album-panorama> wie bisher …</figure>
</main>
</album-raster>
```

- Ein Foto ist ein Link auf `#gross-k` (ohne JavaScript öffnet er die Großansicht, 6). Ein Panorama ist kein
  Link (ARCHITEKTUR 3.1).
- Die Daten, die die Großansicht braucht, stehen als Attribute am `<figure>`. Das Raster baut daraus das
  Ereignis (7.1) und braucht keinen eigenen JSON-Ausschnitt (ARCHITEKTUR 2: Components bauen auf der
  Grundansicht auf).
  - `data-w`, `data-h`: Maße des großen Bildes in px.
  - `data-datum`: Aufnahmedatum als ISO-Text, nur wenn es angezeigt werden soll (`bilddatum_anzeigen`);
    sonst fehlt das Attribut. Bisher stand hier der fertige Text (`data-date`); formatiert wird künftig mit
    `format.js` (ARCHITEKTUR 5).
  - `data-name`: Dateiname zum Speichern, `<Originalname>.jpg` (SPEC 6.3).
- `alt` wie bisher: die Unterschrift, sonst „Foto k".
- `<album-raster>` umschließt das `<main>`; ohne JavaScript ist es ein unbekanntes Element, das seinen Inhalt
  ganz normal zeigt. Ob das Raster ein Shadow DOM bekommt, legt B fest.

### 5.2 Großansicht ohne JavaScript

Nach dem Seiteninhalt, an der Stelle der heutigen Großansicht (`.lb` in `TEMPLATE`):

```html
<album-grossansicht>
  <div class="gross" id="gross-3">
    <a class="gross-zu" href="#foto-3" aria-label="Schließen">…</a>
    <a class="gross-zurueck" href="#gross-2" aria-label="Vorheriges Bild">…</a>
    <div class="gross-mat"><img id="voll-3" loading="lazy" decoding="async" alt="…" width="4000" height="3000" src="data:image/jpeg;base64,…"></div>
    <a class="gross-weiter" href="#gross-4" aria-label="Nächstes Bild">…</a>
    <p class="gross-text"><span>Unterschrift</span><span>12. Juli 2026</span></p>
  </div>
  …
</album-grossansicht>
```

- Je Foto der Galerie ein `gross-k`, in der Reihenfolge der Galerie. Beim ersten fehlt „zurück", beim letzten
  „weiter".
- Das Datum steht hier fertig formatiert (Python, `datum_text`), weil ohne JavaScript nichts formatiert.
- `<album-grossansicht>` umschließt alle `gross-k`. Mit JavaScript ersetzt die Component diesen Inhalt durch ihr
  Shadow DOM (wie das Panorama seinen Streifen, ARCHITEKTUR 8.10) und nimmt nur die Bilder per `id`.

## 6. Großansicht ohne JavaScript

- `.gross` ist unsichtbar; `:target` zeigt es bildschirmfüllend (`position: fixed`), wie in ARCHITEKTUR 3.1
  ausprobiert.
- Die Regeln gelten nur ohne JavaScript (`html:not(.js) .gross:target`). Mit JavaScript bleibt eine Adresse
  mit `#gross-k` wirkungslos; die Großansicht öffnet nur per Klick.
- Aussehen wie die Großansicht mit JavaScript (SPEC 6.3, DESIGN 8): Grund der Großansicht, Bild im
  Passepartout mit festem Rand, runder Knopf zum Schließen oben rechts, schwebende Blätterknöpfe,
  Unterschrift und Datum darunter. Kein Zähler, kein „Speichern", kein Hell/Dunkel-Knopf.
- Das Bild passt sich per `max-width`/`max-height` ein, nie größer als seine eigene Größe.
- Grenzen wie in ARCHITEKTUR 3.1: kein Wischen, keine Tasten, jedes Öffnen und Blättern ist ein Eintrag im
  Verlauf; beim Schließen springt das Foto per `scroll-margin` mit etwas Abstand an den oberen Rand.

## 7. Ereignisse

Am auslösenden Element, `bubbles` und `composed` (ARCHITEKTUR 3.3, 8.10).

### 7.1 `album-grossansicht` – Großansicht öffnen

Ausgelöst vom Raster (Klick auf ein Foto) und von anderen Widgets (Wanderung). Die Großansicht hört am
`document` darauf.

```js
detail = {
  bilder: [{bild: "voll-3", vorschau: "vorschau-3", unterschrift: "…", datum: "2026-07-12",
            name: "IMG_1234.jpg", breite: 4000, hoehe: 3000}, …],
  start: 0
}
```

| Feld | Pflicht | Bedeutung |
|---|---|---|
| `bild` | ja | `id` des großen Bildes |
| `vorschau` | nein | `id` einer kleineren Fassung, die sofort gezeigt wird, bis das große Bild da ist |
| `unterschrift` | nein | Text unter dem Bild |
| `datum` | nein | ISO-Datum; fehlt es, wird kein Datum gezeigt |
| `name` | nein | Dateiname für „Speichern"; fehlt er, `foto.jpg` |
| `breite`, `hoehe` | nein | Maße des großen Bildes, damit die Großansicht vor dem Laden einpassen kann |
| `start` | ja | Stelle in `bilder`, mit der die Großansicht beginnt |

- Erweitert das bisherige `{bild, unterschrift}` (ARCHITEKTUR 8.10) nur um freiwillige Felder. Die Wanderung
  schickt in C zusätzlich `vorschau`, `breite`, `hoehe` und, wo bekannt, `datum` und `name`.
- Der Zähler „i / n" der Großansicht zählt `bilder`. Aus dem Raster sind das die Fotos der Galerie ohne
  Panoramen (wie heute).

### 7.2 `album-thema` – Hell/Dunkel umschalten

Ausgelöst vom Knopf in der Großansicht (SPEC 6.2). Der Rumpf hört am `document` darauf und schaltet um wie mit
seinem eigenen Knopf. Kein `detail`. Damit braucht die Großansicht keinen Zugriff auf den Rumpf.

## 8. Was gleich bleibt

- Aussehen von Raster und Großansicht (ARCHITEKTUR 2); Bedienung der Großansicht mit JavaScript (SPEC 6.3).
- Die Bildgrößen und ihre Einstellungen (`vorschau_klein`, `vorschau_gross`, `vollbild`, Qualität).
- `bilddatum_anzeigen` steuert das Datum in beiden Großansichten.
- Ohne `[galerie]` bleibt jedes Album, wie es ist (G6); neu ist nur die Großansicht ohne JavaScript.

## 9. Aufteilung der Arbeit

Damit A und B parallel laufen können, ohne sich in die Quere zu kommen:

| | ändert | ändert nicht |
|---|---|---|
| **A – Großansicht** | `widgets/grossansicht/` (Component, Testseite, Prüfskript, `GROSSANSICHT.md`) | `fotoalbum.py`; die Testseite schreibt die Grundansicht nach Abschnitt 5 selbst |
| **B – Galerie und Raster** | `fotoalbum.py` (`[galerie]`, Grundansicht nach 4–6, CSS der Großansicht ohne JavaScript), `widgets/raster/`, `RASTER.md`, SPEC, README | `widgets/grossansicht/` |
| **C – Anschluss** | `fotoalbum.py` (Großansicht einbinden, altes `.lb`-HTML, -CSS und -Skript entfernen), `wanderung.js` (erweitertes `detail`), Beschreibungen | – |

- **Übergang in B:** Solange A nicht angeschlossen ist, bleibt das alte Großansicht-Skript im Album. B stellt es
  so um, dass es auf `album-grossansicht` hört und Bilder per `AlbumEinbettung.bildUrl` holt. Das sind wenige
  Zeilen; so funktioniert das Album nach B vollständig, auch ohne A.
- **Reihenfolge:** A und B parallel, jeder mit eigenem Branch und eigenem Pull Request. C beginnt, wenn beide in
  `main` sind.
- **Testfotos:** beide nehmen `erzeugen.foto()` aus `widgets/wanderung/testdaten/erzeugen.py` (einfarbig, mit
  Nummer, verschiedene Formate).
- **Version:** B erhöht `VERSION` (neuer Schlüssel, neues Verhalten ohne JavaScript), C ebenfalls. A allein
  ändert am Album nichts.

## 10. Entscheidungen

Festlegungen nach dem Vorbild der vorhandenen Widgets; vom Nutzer vor der Umsetzung bestätigt.

1. **Bildnummer k** über alle eingebetteten Fotos, Galerie zuerst (4).
2. **Fotos außerhalb der Galerie** bekommen nur die 1280er Vorschau und das große Bild, keine 480er (4). Spart
   einen Block; Widgets wie die Wanderung zeigen die 1280er verkleinert.
3. **Raster ohne eigenen JSON-Ausschnitt;** die Daten stehen als Attribute im HTML (5.1). `data-date` wird zu
   `data-datum` mit ISO-Text.
4. **`<album-raster>` und `<album-grossansicht>` umschließen die Grundansicht** (5).
5. **Großansicht ohne JavaScript nur bei ausgeschaltetem JavaScript** (`html:not(.js)`, 6).
6. **Ereignis erweitert** um freiwillige Felder (7.1), **neues Ereignis `album-thema`** (7.2).
7. **Übergang:** B stellt das alte Großansicht-Skript auf das Ereignis um, statt es sofort zu ersetzen (9).

## 11. Offene Punkte

- Speicherbedarf der Großansicht ohne JavaScript mit 36 großen Bildern als `<img loading="lazy">` ist ungeprüft
  (ARCHITEKTUR 3.1), ebenso Safari und Firefox.
- Ob die Großansicht ohne JavaScript beim Laden einer Adresse mit `#gross-k` das Bild sofort lädt, hängt vom
  Browser ab; geprüft wird das in B.

## 12. Prüfen

Gemeinsam für A, B und C, zusätzlich zu AGENTS.md:

- Aussehen von Raster und Großansicht mit JavaScript gleich wie Version 1.9 (Bildvergleich wie bei Stationen
  und Karte), Desktop und Handy, hell und dunkel.
- Ohne JavaScript: öffnen, blättern, schließen per Link; erstes und letztes Foto; Panoramen werden
  übersprungen.
- Album ohne `[galerie]`: gleiche Fotos, gleiche Reihenfolge, gleiche Größe der Datei bis auf das HTML der
  Großansicht ohne JavaScript.
- Jedes Bild genau einmal in der Datei (Zählung der Base64-Blöcke).

## 13. Anschluss (C, Version 1.11)

- Das Album bindet `<album-grossansicht thema>` um die Großansicht ohne JavaScript ein, sobald die Galerie
  mindestens ein Foto hat; `KOMPONENTEN_BRAUCHEN["grossansicht"] = ["format", "knoepfe", "zeichnen"]`.
- Der Rumpf hört auf `album-thema` (7.2) und schaltet um wie mit seinem eigenen Knopf.
- Entfallen: das alte `.lb`-HTML in `TEMPLATE`, die Regeln `.lb*`, `.speichern`, `.zurueck`/`.weiter`, das
  Großansicht-Skript in `JS`, `I_SAVE` und `RUMPF_BRAUCHT`. `.nav`, `I_PREV`, `I_NEXT` und `I_X` bleiben, weil die
  Großansicht ohne JavaScript sie benutzt.
- Die Wanderung schickt im Ereignis zusätzlich `vorschau`, `breite` und `hoehe` (7.1); `datum` und `name` kennt
  ihr Datenformat bisher nicht. Ihre Testseite benutzt die echte Großansicht statt eines Ersatzes und bettet als
  `gross` das große Bild ein.
- Die Testseite der Großansicht benutzt `<album-raster>` und `fotoalbum.gross_figur` statt eigener Ersatzteile.
- Geprüft in Chrome (Playwright): geöffnete Großansicht im Album pixelgleich mit Version 1.10 (Desktop und Handy,
  hell und dunkel; erstes, hochkantes und letztes Foto); Hell/Dunkel-Knopf der Großansicht; Großansicht aus der
  Wanderung; alle Prüfskripte. Die Seite selbst wich beim Bildvergleich um wenige Farbstufen in den
  Rasterbildern ab, ebenso zwischen zwei Läufen desselben Stands (Verkleinern im Browser nicht ganz
  deterministisch). Nicht geprüft: Safari, Firefox, echte Geräte.
