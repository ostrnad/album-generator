# RASTER – Galerie, Grundansicht und das Raster-Widget

**Stand: umgesetzt (Version 1.10)**, Entscheidungen (Abschnitt 13) vom Nutzer bestätigt. Was geprüft ist, steht
in Abschnitt 17, offene Punkte in Abschnitt 14. Dies ist Vorhaben B aus [GRUNDANSICHT.md](GRUNDANSICHT.md): die Tabelle `[galerie]` (SPEC 9.6), das neue HTML der
Grundansicht samt Großansicht ohne JavaScript und das Fotoraster als Web Component `<album-raster>` in
`widgets/raster/`.

Dieses Dokument baut auf GRUNDANSICHT.md auf (gemeinsame, vom Nutzer bestätigte Grundlage für A, B und C) und
wiederholt von dort nur, was für die Umsetzung nötig ist. Weitere Grundlagen: [ARCHITEKTUR.md](ARCHITEKTUR.md)
(2, 3.1, 3.4), [SPEC.md](SPEC.md) (6.1, 6.3, 9.6, G6), [DESIGN.md](DESIGN.md). Vorbilder sind
[STATIONEN.md](STATIONEN.md) und [KARTE.md](KARTE.md).

## 1. Zweck

- **Galerie:** Mit `[galerie]` legt man fest, welche Fotos im Raster stehen, in welcher Reihenfolge und mit
  welcher Unterschrift, unabhängig von der Reihenfolge der `[[bild]]`-Blöcke. Ohne `[galerie]` bleibt alles wie
  bisher (G6).
- **Grundansicht:** Der Bau schreibt Raster und Großansicht ohne JavaScript als fertiges HTML (G2′). Damit ist
  G2′ vollständig: Ohne JavaScript öffnet ein Klick auf ein Foto eine einfache Großansicht.
- **Raster als Component:** `<album-raster>` übernimmt das HTML der Grundansicht und löst beim Klick auf ein
  Foto das Ereignis `album-grossansicht` aus (GRUNDANSICHT 7.1). Die Großansicht selbst ist Sache von A; bis C
  hörte das bisherige Großansicht-Skript auf das Ereignis (Abschnitt 9). Seit Version 1.11 tut das
  `<album-grossansicht>`.
- Aussehen von Raster und Großansicht mit JavaScript bleibt pixelgleich mit Version 1.9 (ARCHITEKTUR 2).

## 2. Begriffe

Wie GRUNDANSICHT 2: **Galerie**, **Foto** (ein `[[bild]]`, das kein Panorama ist), **Bildnummer k**,
**Grundansicht**, **Großansicht ohne JavaScript**. Dazu:

| Begriff | Bedeutung |
|---|---|
| Verweis | ein Eintrag in `[galerie].bilder`; nennt ein `[[bild]]` über dessen `datei` |
| altes Großansicht-Skript | die Großansicht in `JS` und `.lb` in `TEMPLATE` (Version 1.9); in Version 1.11 (C) entfallen |

## 3. Konfiguration: `[galerie]`

```toml
[galerie]
bilder = [
  "IMG_1300.jpg",
  { bild = "IMG_1234.jpg", unterschrift = "Andere Unterschrift im Raster" },
]
```

### 3.1 Schlüssel

`[galerie]`

| Schlüssel | Standard | Regel |
|---|---|---|
| `bilder` | – | Pflicht, sobald es `[galerie]` gibt; Liste mit mindestens einem Eintrag |

Ein Eintrag in `bilder` ist

- ein **Text**: der Wert von `datei` eines `[[bild]]`, oder
- eine **Tabelle** mit `bild` (Pflicht, Text wie oben) und `unterschrift` (optional, Text).

Regeln:

- **Verweis** ist der Wert von `datei`, genau so geschrieben (SPEC 9.6): Groß- und Kleinschreibung zählt, kein
  Vergleich von Pfaden (`./a.jpg` ist nicht `a.jpg`). Leerzeichen am Rand werden wie bei `datei` entfernt.
- **Unterschrift:** Steht `unterschrift` am Eintrag, gilt sie, auch wenn sie leer ist (so lässt sich eine
  Unterschrift nur im Raster weglassen, Entscheidung 4). Sonst gilt die des `[[bild]]`. Sie gilt im Raster und
  in der Großansicht, wenn diese aus dem Raster geöffnet wird.
- **Panoramen** dürfen in `bilder` stehen und erscheinen im Raster wie bisher; die Unterschrift am Eintrag gilt
  auch für sie.
- **Fuß „N Fotos"** zählt die Galerie samt Panoramen. Ohne `[galerie]` sind das alle `[[bild]]`, wie bisher.
- Jedes `[[bild]]` wird weiter vollständig geprüft (Datei vorhanden, `datum`, `panorama_bildwinkel`, SPEC 4),
  auch wenn nichts darauf verweist (Entscheidung 5).

### 3.2 Fehler

Abbruch über `fehler()`, jeweils mit Hinweis, was zu tun ist:

| Fall | Meldung |
|---|---|
| `galerie` ist keine Tabelle | `'galerie' muss eine Tabelle sein: [galerie] mit bilder = [ … ].` |
| unbekannter Schlüssel in `[galerie]` | `[galerie]: unbekannter Schlüssel 'x'. Erlaubt ist nur 'bilder'.` |
| `bilder` fehlt, ist keine Liste oder ist leer | `[galerie]: 'bilder' fehlt oder ist leer. Bitte die Fotos des Rasters eintragen oder [galerie] entfernen (dann zeigt das Raster alle [[bild]]).` |
| Eintrag weder Text noch Tabelle | `[galerie] Eintrag n: erwartet einen Dateinamen oder { bild = "…", unterschrift = "…" }.` |
| Tabelle ohne `bild` oder mit leerem `bild` | `[galerie] Eintrag n: 'bild' fehlt.` |
| unbekannter Schlüssel am Eintrag | `[galerie] Eintrag n: unbekannter Schlüssel 'x'. Erlaubt: bild, unterschrift.` |
| `bild` oder `unterschrift` kein Text | `[galerie] Eintrag n: 'unterschrift' muss Text sein.` (bzw. `'bild'`) |
| Verweis auf eine Datei, die es in `[[bild]]` nicht gibt | `[galerie] Eintrag n: 'x' gibt es in keinem [[bild]]. Der Name muss genau wie bei 'datei' geschrieben sein.` |
| dasselbe Bild zweimal in `bilder` | `[galerie]: 'x' steht zweimal in 'bilder' (Eintrag 2 und 5).` |
| dieselbe `datei` mehrfach in `[[bild]]`, und ein Verweis zeigt darauf | `'x' steht mehrfach als 'datei' in [[bild]] (Bild 3 und 7), [galerie] verweist darauf. Bitte einen der Blöcke entfernen.` |

Steht dieselbe `datei` mehrfach in `[[bild]]`, ohne dass ein Verweis darauf zeigt, bleibt das erlaubt (G6);
ohne `[galerie]` erscheinen beide wie bisher.

### 3.3 Warnung

Ein `[[bild]]`, auf das nichts verweist (weder `[galerie]` noch eine Wanderung), wird nicht verarbeitet und nicht
eingebettet (SPEC 9.6). Der Bau
meldet das in einer Zeile, wie die übrigen Hinweise auf der Standardausgabe, und läuft weiter:

```
Hinweis: 2 Bilder stehen weder in [galerie] noch in einer Wanderung und werden nicht eingebettet: IMG_0007.jpg, IMG_0012.jpg
```

Bis die Wanderung angeschlossen ist, verweist nur `[galerie]` auf Bilder; ohne `[galerie]` gibt es die Warnung
nie.

### 3.4 Was `init` schreibt

Keine `[galerie]`, nur ein auskommentiertes Beispiel mit Erklärung, nach den `[[bild]]`-Blöcken und vor den
Stationen (AGENTS.md Regel 8). Die ersten beiden Bilder des Ordners dienen als Beispiel:

```toml
# ── Galerie (optional) ──
# Ohne [galerie] zeigt das Raster alle [[bild]] in der Reihenfolge oben. Mit [galerie] stehen nur die hier
# genannten Bilder im Raster, in dieser Reihenfolge; ein Eintrag ist der Dateiname wie bei 'datei' oder
# { bild = "…", unterschrift = "…" }, wenn die Unterschrift im Raster anders sein soll.
# Bilder, die hier fehlen, werden nicht eingebettet, außer eine Wanderung zeigt sie.
# [galerie]
# bilder = [
#   "IMG_0001.HEIC",
#   { bild = "IMG_0002.HEIC", unterschrift = "Andere Unterschrift im Raster" },
# ]
```

## 4. Aufbereitung beim Bauen

### 4.1 Reihenfolge und Bildnummer

1. `[[bild]]` lesen und prüfen wie bisher.
2. Galerie bestimmen: mit `[galerie]` die Verweise in ihrer Reihenfolge (3.1), sonst alle `[[bild]]` in
   Dateireihenfolge. Je Eintrag: das `[[bild]]` und die geltende Unterschrift.
3. Verarbeitet werden nur Bilder, auf die etwas verweist (heute nur die Galerie), jedes genau einmal.
4. **Bildnummer k** (GRUNDANSICHT 4): die Fotos der Galerie in ihrer Reihenfolge 1 … n, Panoramen zählen nicht
   mit (sie behalten `pano-N`, gezählt in der Reihenfolge der Galerie). Fotos außerhalb der Galerie (n + 1 …,
   nur die 1280er Vorschau und das große Bild als `<script>`-Block) gibt es erst, wenn ein anderes Widget auf
   Bilder verweist; B legt dafür nichts an (Entscheidung 8).

Folgen für ein Album ohne `[galerie]`: gleiche Bilder, gleiche Reihenfolge. Neu sind nur die `id`s (4.2), das
HTML der Großansicht ohne JavaScript (6) und dass die 480er Vorschau nicht mehr doppelt in der Datei steht
(5.1, Entscheidung 3).

### 4.2 `id`s

| `id` | was |
|---|---|
| `foto-k` | `<figure class="foto">` im Raster |
| `vorschau-k` | `<img>` im Raster mit `srcset` (480er und 1280er) |
| `gross-k` | Element der Großansicht ohne JavaScript |
| `voll-k` | großes Bild: `<img loading="lazy">` in `gross-k` |
| `pano-N` | Panorama in voller Auflösung, `<script>`-Block (unverändert) |

Das große Bild steht nicht mehr in `<script type="text/plain" id="voll-N">` (bisher ab 0 gezählt), sondern als
`<img>` in der Großansicht ohne JavaScript (ARCHITEKTUR 3.4). Aufgelöst wird jede `id` mit
`AlbumEinbettung.bildUrl(id)`.

### 4.3 Aufbau der Datei

Die großen Base64-Blöcke werden weiter stückweise in die Datei geschrieben (SPEC 5):

```
… Kopf, Hinweis, Stationen, Karte
<album-raster><main class="raster">        ← %%FOTOS%%: je Foto bzw. Panorama ein <figure>
</main></album-raster> <footer>
<album-grossansicht> … </album-grossansicht> ← %%GROSS%%: je Foto der Galerie ein gross-k (neu)
%%DATEN%% (pano-N, karte-1), %%WIDGETDATEN%%, <script>
```

`TEMPLATE` bekommt dafür den Platzhalter `%%GROSS%%`; `cmd_build` teilt die Seite an `%%FOTOS%%`, `%%GROSS%%`
und `%%DATEN%%`.

## 5. HTML der Grundansicht

### 5.1 Raster

Wie GRUNDANSICHT 5.1:

```html
<album-raster>
<main class="raster">
<figure class="foto" id="foto-3" data-w="4000" data-h="3000" data-datum="2026-07-12" data-name="IMG_1234.jpg">
  <a class="mat" href="#gross-3"><img id="vorschau-3" style="width:100%;aspect-ratio:4000/3000" alt="…"
     loading="lazy" decoding="async" sizes="(max-width: 700px) 42vw, 300px"
     srcset="data:image/jpeg;base64,… 480w, data:image/jpeg;base64,… 1280w"></a>
  <figcaption>Unterschrift</figcaption>
</figure>
<figure class="pano">… <album-panorama> wie bisher …</figure>
</main>
</album-raster>
```

- **Passepartout als Link:** Aus `<div class="mat">` wird `<a class="mat" href="#gross-k">`. Die Regeln für
  `.mat` bleiben; dazu `color:inherit` und der Mauszeiger `zoom-in` auch ohne JavaScript. Ein Panorama ist kein
  Link (ARCHITEKTUR 3.1).
- **Attribute am `<figure>`:** `data-w`, `data-h` (Maße des großen Bildes), `data-datum` (ISO, nur bei
  `bilddatum_anzeigen` und vorhandenem Datum), `data-name` (`<Originalname>.jpg`). `data-i` und `data-date`
  entfallen.
- **`alt`:** die Unterschrift, sonst „Foto k" (GRUNDANSICHT 5.1). Bisher zählte die Nummer Panoramen mit; sie
  ist nicht sichtbar.
- **Kein `src` mehr:** Bisher stand die 480er Vorschau zweimal im `<img>`, in `srcset` und in `src`. Bei
  Breitenangaben (`480w`) wählen Browser nur aus `srcset`; `src` ist dann nur Rückfall für Browser ohne
  `srcset`. Ohne `src` ist jede Vorschau genau einmal in der Datei (GRUNDANSICHT 12) und die Datei je Foto um
  die 480er Vorschau kleiner (Entscheidung 3).
- `<album-raster>` umschließt `<main>` (GRUNDANSICHT Entscheidung 4). Ohne JavaScript ist es ein unbekanntes
  Element und zeigt seinen Inhalt normal; es bekommt `display:block`, damit es im Spaltenlayout der Seite wie
  bisher `<main>` sitzt.
- `.foto` bekommt `scroll-margin-top` (24 px, am Handy 16 px), damit ein Foto beim Schließen der Großansicht ohne
  JavaScript nicht am Fensterrand klebt (GRUNDANSICHT 6). Mit JavaScript wirkt das nicht.

### 5.2 Großansicht ohne JavaScript

Wie GRUNDANSICHT 5.2, nach `.seite` und vor dem alten `.lb`:

```html
<album-grossansicht>
<div class="gross" id="gross-3">
  <a class="rund gross-zu" href="#foto-3" aria-label="Schließen">✕-Symbol</a>
  <a class="nav gross-zurueck" href="#gross-2" aria-label="Vorheriges Bild">‹-Symbol</a>
  <div class="gross-mat"><img id="voll-3" loading="lazy" decoding="async" alt="…" width="4000" height="3000"
       src="data:image/jpeg;base64,…"></div>
  <a class="nav gross-weiter" href="#gross-4" aria-label="Nächstes Bild">›-Symbol</a>
  <p class="gross-text"><span class="gross-unterschrift">Unterschrift</span><span class="gross-datum">12. Juli 2026</span></p>
</div>
…
</album-grossansicht>
```

- Je Foto der Galerie ein `gross-k`, in der Reihenfolge der Galerie; Panoramen haben keins, Blättern
  überspringt sie also. Beim ersten Foto fehlt „zurück", beim letzten „weiter".
- Symbole wie in der Großansicht mit JavaScript (`I_X`, `I_PREV`, `I_NEXT`).
- Unterschrift wie im Raster (also mit `[galerie]` die des Eintrags); Datum fertig formatiert mit `datum_text`,
  nur bei `bilddatum_anzeigen`. Leere Teile entfallen.
- `alt` wie im Raster.

## 6. Großansicht ohne JavaScript: Aussehen

- `.gross` ist unsichtbar (`display:none`). Nur ohne JavaScript zeigt `html:not(.js) .gross:target` es
  bildschirmfüllend (`position:fixed; inset:0`, über allem). Mit JavaScript bleibt `#gross-k` in der Adresse
  wirkungslos (GRUNDANSICHT Entscheidung 5).
- **Aufbau und Maße wie `.lb`** (Version 1.9), damit beide gleich aussehen (DESIGN 8):
  - Grund „Grund Großansicht" (`--lb-bg`); Raster aus drei Zeilen (oben, Bühne, Text) und am Desktop drei
    Spalten (48 px, Bühne, 48 px), Abstand 12 px senkrecht und 24 px waagrecht, Rand 20/28/28 px.
  - oben rechts der runde Knopf zum Schließen (44 px, Rand in `--lb-muted`); kein Zähler, kein „Speichern",
    kein Hell/Dunkel-Knopf (GRUNDANSICHT 6). Die Zeile ist so hoch wie bei `.lb`, damit Bild und Text an
    derselben Stelle stehen.
  - Blätterknöpfe 48 px in „Schwebend" (`--nav-bg`, `--nav-shadow`), senkrecht mittig links und rechts der
    Bühne.
  - Bild im Passepartout mit festem Rand 28 px (`--mat`, `--mat-shadow` plus der Schatten von `.lb-mat`).
  - Unterschrift 18 px, Datum 14 px in `--lb-muted`, mittig, Mindesthöhe 46 px.
  - Handy (bis 700 px): wie `.lb` zwei Spalten, Blätterknöpfe unter dem Text links und rechts, Rand 16 px,
    Passepartout 14 px, Unterschrift 17 px.
- **Einpassen ohne Skript:** Das `<img>` hat `width`/`height` (Seitenverhältnis schon vor dem Laden),
  `width:auto; height:auto` und `max-width`/`max-height` aus der Fenstergröße abzüglich der festen Teile, z. B.
  `max-height: calc(100vh - <oben, Text, Abstände, Ränder, Passepartout>)`, mit `100dvh`, wo vorhanden (Handy
  mit Adressleiste). Größer als seine eigene Größe wird es nie. Die genauen Werte werden bei der Umsetzung aus
  `.lb` abgeleitet und per Bildschirmfoto mit der Großansicht mit JavaScript verglichen (16).
- Grenzen wie ARCHITEKTUR 3.1: kein Wischen, keine Tasten, kein Schließen per Klick neben das Bild; jedes Öffnen
  und Blättern ist ein Eintrag im Verlauf; die Seite dahinter bleibt scrollbar (sie ist verdeckt); Speichern
  nur über das Kontextmenü des Browsers.

## 7. Raster als Component: `<album-raster>`

### 7.1 Aufbau

- Datei `widgets/raster/raster.js`, braucht nichts aus `widgets/gemeinsam/` (auch nicht `einbettung.js`; der
  Bau bindet diese aber ohnehin mit ein, sobald es eine Component gibt).
- **Kein Shadow DOM** (Entscheidung 1). Das Raster hat keine eigene Darstellung: Es zeigt das HTML der
  Grundansicht, dessen CSS ohnehin im Rumpf stehen muss, damit es ohne JavaScript aussieht wie mit. Ein Shadow
  DOM mit einem einzigen `<slot>` brächte nichts außer Aufwand; das CSS doppelt in die Component zu legen
  hieße, zwei Stände pflegen. Die Component fügt nur Verhalten hinzu.
- Keine Eingabe-Eigenschaft `daten`, kein JSON-Ausschnitt (GRUNDANSICHT Entscheidung 3); kein `data-daten`.
- Attribut `aktiv`, sobald das Widget läuft (wie die anderen).
- Die Panoramen im Raster bleiben eigene Elemente `<album-panorama>`; das Raster fasst sie nicht an.

### 7.2 Klick

- Ein Klick-Abhörer am Element selbst (Ereignisdelegation): Ein Klick auf ein `a.mat` innerhalb eines
  `figure.foto` verhindert den Sprung zum Anker (`preventDefault`) und löst `album-grossansicht` aus.
  Ereignisdelegation heißt: Die Fotos werden erst beim Klick gesammelt; das Raster braucht also nicht zu
  warten, bis sein Inhalt da ist, und kommt mit Fotos zurecht, die später hinzukommen (Testseite).
- Tastatur: Der Link ist von sich aus mit Tab erreichbar und öffnet mit Enter (Klick-Ereignis). Leertaste wie
  bisher gibt es nicht mehr (G5, keine Anforderung).
- Mittel- oder Strg-Klick werden ebenfalls abgefangen (ein neuer Tab mit `#gross-k` zeigte mit JavaScript
  nichts).

### 7.3 Ereignis `album-grossansicht`

Ausgelöst am angeklickten `a.mat`, `bubbles` und `composed` (GRUNDANSICHT 7.1). `detail` aus den Attributen
der Grundansicht:

```js
{bilder: [{bild: "voll-1", vorschau: "vorschau-1", unterschrift: "…", datum: "2026-07-12",
           name: "IMG_1234.jpg", breite: 4000, hoehe: 3000}, …],
 start: 2}
```

- `bilder`: alle `figure.foto` des Rasters in ihrer Reihenfolge (ohne Panoramen). Die Nummer k kommt aus der
  `id` `foto-k`; daraus `bild: "voll-k"` und `vorschau: "vorschau-k"` (`id`-Schema GRUNDANSICHT 4).
- `unterschrift`: Text der `<figcaption>`; fehlt sie, fehlt das Feld.
- `datum`: `data-datum`; fehlt das Attribut, fehlt das Feld.
- `name`: `data-name`; `breite`, `hoehe`: `data-w`, `data-h` als Zahlen.
- `start`: Stelle des angeklickten Fotos in `bilder`.

### 7.4 Aussehen

Unverändert (Version 1.9): Raster, Passepartout, Unterschrift. Der Mauszeiger `zoom-in` auf dem Passepartout gilt
künftig immer (der Link öffnet auch ohne JavaScript eine Großansicht). Mit Fokus zeigt der Link den Ring wie
bisher das Passepartout mit `role="button"` (`:focus-visible`).

## 8. Gemeinsame Teile

### 8.1 Mitbenutzt

- `datum_text` (Python) für das Datum der Großansicht ohne JavaScript, `AlbumFormat.datum` (`format.js`) für
  das Datum der Großansicht mit JavaScript; beide werden schon gegeneinander geprüft (KARTE 15).
- `AlbumEinbettung.bildUrl` für die Bilder im alten Großansicht-Skript (9).
- Die Symbole `I_X`, `I_PREV`, `I_NEXT` und die Knopfklassen `.rund` und `.nav` im Rumpf, für beide
  Großansichten.

### 8.2 Bewusst nicht gemeinsam

- **Kein gemeinsamer Helfer zum Auslösen der Großansicht.** Raster und Wanderung bauen `detail` aus
  verschiedenen Quellen (Attribute im HTML, JSON); gemeinsam wäre nur der eine Aufruf von `dispatchEvent`.
- **Kein eigenes CSS-File für das Raster.** Das CSS der Grundansicht (Raster und Großansicht ohne JavaScript)
  bleibt im Rumpf (`CSS` in `fotoalbum.py`), weil es ohne JavaScript gebraucht wird (7.1). Die Großansicht mit
  JavaScript (A) bringt ihr eigenes CSS im Shadow DOM mit.

## 9. Übergang: altes Großansicht-Skript

*Abgeschlossen in Version 1.11:* Die Großansicht ist angeschlossen, das alte Skript und `RUMPF_BRAUCHT` sind
entfallen (GRUNDANSICHT 13). Der Abschnitt beschreibt den Stand von Version 1.10.

Solange A nicht angeschlossen ist (C), bleibt die alte Großansicht (`.lb` in `TEMPLATE`, Regeln `.lb*` in `CSS`,
Skript in `JS`). B stellt das Skript so um, dass das Album nach B vollständig funktioniert, auch ohne A
(GRUNDANSICHT 9):

- Es sammelt die Fotos nicht mehr selbst, sondern hört am `document` auf `album-grossansicht` und zeigt
  `detail.bilder` ab `detail.start`. Damit kann es auch die Wanderung öffnen, sobald sie angeschlossen ist.
- **Sofortbild:** `vorschau` per `AlbumEinbettung.bildUrl`. Ist die Vorschau ein `<img>` mit `srcset`, nimmt das
  Skript wie bisher den größten Eintrag (die 1280er), nicht das gerade im Raster gezeigte Bild (`currentSrc`,
  am Handy die 480er). So bleibt SPEC 6.3 („zeigt sofort die 1280er Vorschau") erhalten.
- **Großes Bild:** `bild` per `AlbumEinbettung.bildUrl`. Das ist jetzt die Data-URL des `<img>` der Großansicht
  ohne JavaScript; das Skript setzt sie wie bisher erst nach dem Laden ein.
- **Speichern:** Data-URL in eine Blob-URL umwandeln (große Data-URLs als Download-Link sind in manchen Browsern
  begrenzt), höchstens 4 gleichzeitig wie bisher; Dateiname `name`, sonst `foto.jpg`.
- **Einpassen:** mit `breite`/`hoehe`; fehlen sie, mit den Maßen des geladenen Bildes.
- **Unterschrift, Datum, Zähler:** `unterschrift`; `datum` formatiert mit `AlbumFormat.datum`; der Zähler zählt
  `bilder` (aus dem Raster also die Fotos der Galerie ohne Panoramen, wie bisher).
- **Fokus** kehrt beim Schließen zum auslösenden Element zurück (`composedPath()[0]`).
- Bedienung sonst unverändert (SPEC 6.3): Pfeile, Pfeiltasten, Wischen, Esc, Klick neben das Bild, Zurück-Taste,
  Hell/Dunkel-Knopf.
- Weil das Skript `AlbumEinbettung` und `AlbumFormat` braucht, bindet der Bau `einbettung.js` und `format.js`
  immer mit ein. `KOMPONENTEN_BRAUCHEN["raster"]` bleibt leer; für den Rumpf gibt es bis C eine eigene Liste
  `RUMPF_BRAUCHT = ["format"]` (Entscheidung 7), die C mit dem alten Skript entfernt.
- Folge: Jedes Album hat jetzt mindestens eine Component (`raster`) und damit den JSON-Block `album-daten` und
  das Übergabeskript, auch wenn `widgets` darin leer ist.

## 10. Schnittstellen

### 10.1 `<album-raster>`

| | |
|---|---|
| Datei | `widgets/raster/raster.js`, braucht nichts |
| Element | `<album-raster>` |
| Eingabe | keine Eigenschaft; das HTML der Grundansicht als Inhalt (5.1) |
| Inhalt | `<main class="raster">` mit `figure.foto` (Attribute 5.1) und `figure.pano` |
| Bilddaten | keine eigenen; im Ereignis die `id`s `voll-k` und `vorschau-k` |
| Farben, Schrift | keine eigenen; das CSS des Rumpfs gilt (kein Shadow DOM) |
| Ereignisse | `album-grossansicht` (7.3) |
| Zustand | Attribut `aktiv`, sobald das Widget läuft |

### 10.2 Im Album

```html
<album-raster><main class="raster">…</main></album-raster>
…
<album-grossansicht><div class="gross" id="gross-1">…</div>…</album-grossansicht>
```

`komponenten` bekommt immer `raster`. Seit Version 1.11 steht `<album-grossansicht thema>`; die Component ersetzt
mit JavaScript ihren Inhalt durch ihr Shadow DOM (GROSSANSICHT 4.3). In Version 1.10 war sie ein unbekanntes
Element, dessen Inhalt mit JavaScript unsichtbar blieb (`.gross` ist `display:none`).

## 11. Allgemeines

### 11.1 Ohne JavaScript

- Kopf, Hinweis (wenn das Album mehr als Fotos hat), Raster mit allen Fotos der Galerie samt Unterschriften,
  Fuß; dazu jetzt die Großansicht ohne JavaScript (6). Damit ist G2′ vollständig.
- Am Hinweis ändert sich nichts: Das Raster fehlt ohne JavaScript nicht.
- Panoramen: flacher Streifen, kein Link (ARCHITEKTUR 3.1).

### 11.2 Hell und Dunkel

Nur Farben aus DESIGN 2 über CSS-Variablen. Die Großansicht ohne JavaScript folgt der Systemeinstellung (ohne
JavaScript gibt es keinen Umschalter); dunkle Werte kommen wie bisher aus `DARK_VARS`. Keine neuen Farben.

### 11.3 Abgrenzung

- `widgets/grossansicht/` (A) wird nicht angefasst (GRUNDANSICHT 9).
- Die Wanderung bleibt unangeschlossen; Fotos außerhalb der Galerie gibt es noch nicht (4.1).
- Kein neues Ereignis außer dem schon festgelegten `album-grossansicht`; `album-thema` (GRUNDANSICHT 7.2) gehört
  zu A und C.

### 11.4 Grundsätze

- **G1:** Alle Bilder, Code und Daten in der Datei; jedes Bild genau einmal (4.3, 5.1).
- **G2′:** Ohne JavaScript Raster und einfache Großansicht (11.1).
- **G3:** Keine Metadaten; `data-datum` steht nur, wo es angezeigt wird (`bilddatum_anzeigen`), wie bisher der
  fertige Text.
- **G6:** Ohne `[galerie]` dieselben Fotos in derselben Reihenfolge mit denselben Unterschriften; neu nur die
  Großansicht ohne JavaScript. `[galerie]` ist optional, kein bisheriger Schlüssel ändert seine Bedeutung.

## 12. Version

`VERSION = "1.10"` mit dem ersten Schritt, der das Verhalten ändert (15, Schritt 2); SPEC.md und README.md im
selben Commit. Die folgenden Schritte auf diesem Branch bleiben bei 1.10 und ziehen SPEC und README jeweils mit.

## 13. Entscheidungen

Festlegungen, die GRUNDANSICHT.md B überlässt oder nicht ausdrücklich regelt. Vom Nutzer vor der Umsetzung
bestätigt („Passt so").

1. **Kein Shadow DOM für `<album-raster>`** (7.1): Die Component fügt nur Verhalten hinzu; das CSS bleibt im
   Rumpf. Alternative: Shadow DOM mit `<slot>`; brächte keine Kapselung, weil der Inhalt im Light DOM bleibt.
2. **Ereignisdelegation, Daten erst beim Klick** aus den Attributen gesammelt (7.2, 7.3).
3. **`src` am `<img>` des Rasters entfällt** (5.1): sonst stünde jede 480er Vorschau zweimal in der Datei.
   Folge: Browser ohne `srcset` (vor 2014) zeigen keine Vorschau.
4. **`unterschrift` am Eintrag gilt auch leer** (3.1): `unterschrift = ""` nimmt die Unterschrift im Raster
   weg. Alternative: leer heißt „die des `[[bild]]`".
5. **Alle `[[bild]]` werden geprüft**, auch solche, auf die nichts verweist (3.1): Eine fehlende Datei ist
   weiter ein Fehler, auch wenn das Bild nicht in der Galerie steht. Alternative: nicht verwiesene Bilder gar
   nicht prüfen.
6. **Strenge Prüfung der Einträge** (3.2): `bild` und `unterschrift` müssen Text sein. Bei `[[bild]]` wird
   bisher jeder Wert in Text umgewandelt; für den neuen Schlüssel ist ein Fehler hilfreicher.
7. **Übergang** (9): das alte Skript hört auf `album-grossansicht`, nimmt die 1280er als Sofortbild, wandelt
   zum Speichern in eine Blob-URL; `format.js` kommt über `RUMPF_BRAUCHT` dazu, bis C das Skript entfernt.
8. **Keine Fotos außerhalb der Galerie in B** (4.1): Die Nummerierung ist so angelegt, dass sie später
   angehängt werden (n + 1 …), es entsteht aber noch kein Code dafür, weil noch kein Widget auf Bilder verweist.
9. **Maße der Großansicht ohne JavaScript aus `.lb` übernommen** (6), einschließlich gleich hoher Kopfzeile,
   damit Bild und Text an derselben Stelle stehen wie mit JavaScript.
10. **Meldung für nicht verwiesene Bilder** als eine Zeile `Hinweis: …` (3.3), wie die übrigen Hinweise des
    Baus.
11. **`alt` „Foto k"** zählt künftig nur Fotos (5.1, wie GRUNDANSICHT); bisher zählten Panoramen mit. Nicht
    sichtbar.

## 14. Offene Punkte

- Speicherbedarf der Großansicht ohne JavaScript mit vielen großen Bildern als `<img loading="lazy">` (GRUNDANSICHT
  11); geprüft wird nur mit den kleinen Testfotos.
- Ob ein Browser beim Laden einer Adresse mit `#gross-k` das Bild sofort zeigt (GRUNDANSICHT 11): wird in Chrome
  geprüft (16), Safari und Firefox bleiben ungeprüft.
- **Befund: Ohne JavaScript lädt der Browser alle großen Bilder sofort.** Der HTML-Standard schaltet Lazy Loading
  ab, wenn Scripting aus ist (Datenschutz); Chrome hält sich daran (Prüfskript, 16). Mit JavaScript lädt keines
  der großen `<img>` der Großansicht ohne JavaScript (geprüft). Ob das Laden ohne JavaScript auch das Dekodieren
  aller Bilder bedeutet, und was das bei 36 großen Fotos am Handy für den Speicher heißt, ist ungeprüft. Die
  Bilddaten stehen ohnehin in der Datei; teuer wäre nur das Dekodieren.
- **Hinweis für A:** `AlbumEinbettung.bildUrl` liefert für ein `<img>` dessen `currentSrc`; für `vorschau-k` ist
  das am Handy die 480er. Wer die 1280er will (wie das alte Skript, 9), nimmt den größten `srcset`-Eintrag. Und
  für `voll-k` ist das Ergebnis eine Data-URL; zum Speichern ist eine Blob-URL verlässlicher.
  `einbettung.js` ändert B nicht, weil A und C sie ebenfalls benutzen.

## 15. Implementierungsplan

Alle Schritte sind umgesetzt (Branch `feat/raster`). Abweichungen vom Plan: In Schritt 6 hat der gemeinsame
Rahmen der Testseiten (`widgets/gemeinsam/testseite.py`) gelernt, fertige Seiten als Fall zu nehmen; in Schritt 4
mussten die Prüfskripte von Stationen und Karte angepasst werden, weil jedes Album jetzt `album-daten` und Code
enthält (sie prüfen nun, dass nichts *ihres* Widgets da ist).

Branch `feat/raster`. Jeder Schritt ist ein eigener Commit und wird vor dem nächsten geprüft
(`ast.parse`, `init`/`build` eines Testordners, vorhandene Prüfskripte).

**Schritt 1 – Beschreibung.** Dieses Dokument; Verweise in AGENTS.md und GRUNDANSICHT.md (Stand).

**Schritt 2 – `[galerie]`, Version 1.10.**

- `galerie_lesen(cfg, eintraege)` in `fotoalbum.py`: prüft nach 3.2, liefert die Galerie (Bild und geltende
  Unterschrift je Eintrag) und die Liste der nicht verwiesenen Bilder.
- `cmd_build`: nur verwiesene Bilder verarbeiten; Raster in der Reihenfolge der Galerie mit deren Unterschrift;
  Fuß zählt die Galerie; Warnung 3.3. HTML noch wie bisher.
- `cmd_init`: auskommentiertes Beispiel 3.4.
- `VERSION = "1.10"`; SPEC.md (4, 5, 6.1, 9.6), README.md (Konfiguration, Satz zur Reihenfolge).

**Schritt 3 – `<album-raster>`.** `widgets/raster/raster.js` nach 7 und 10.1; noch nicht im Album benutzt.

**Schritt 4 – Neues HTML des Rasters, Übergang.**

- Raster nach 5.1 (`id`s, `a.mat`, `data-datum`, kein `src`), umschlossen von `<album-raster>`; Komponente
  `raster` immer dabei; `RUMPF_BRAUCHT`.
- Großes Bild vorerst als `<script type="application/octet-stream" id="voll-k">` (eingebettet), damit jeder
  Schritt für sich funktioniert; `bildUrl` findet es dort wie später im `<img>`.
- Altes Großansicht-Skript nach 9 umstellen.
- Bildvergleich mit `main` (16): Raster und Großansicht mit JavaScript pixelgleich.

**Schritt 5 – Großansicht ohne JavaScript.**

- `%%GROSS%%` in `TEMPLATE`, `<album-grossansicht>` mit `gross-k` nach 5.2; das große Bild wandert aus dem
  `<script>`-Block in `voll-k` als `<img loading="lazy">`.
- CSS nach 6 in `CSS` (helle Werte) bzw. über die vorhandenen Variablen (dunkel); `scroll-margin-top`.
- Ansehen ohne JavaScript, Desktop und Handy, hell und dunkel; Vergleich mit der Großansicht mit JavaScript.

**Schritt 6 – Testseite und Beispielalbum.** `widgets/raster/testseite.py`: Testfotos aus `erzeugen.foto()`
(`widgets/wanderung/testdaten/erzeugen.py`), Panorama aus `widgets/panorama/testdaten/erzeugen.py`. Weil das
Raster die Grundansicht ist, die der Bau schreibt, ist jeder Fall ein kleines Album aus `cmd_build`; die
Übersicht zeigt es wie die anderen Testseiten in Handy- und Desktopbreite und ohne JavaScript. Fälle in 16.
Dazu ein Beispielalbum mit Stationen, Karte (lokaler Kachelserver) und Galerie.

**Schritt 7 – Prüfskript.** `widgets/raster/pruefen.py` nach dem Muster der anderen (16), Exit-Code 1 bei
Fehlern; im Workflow `.github/workflows/testseiten.yml` mit `--ohne-browser`.

**Schritt 8 – Beschreibungen nachziehen.** SPEC.md (G2 → G2′ vollständig, 6.1, 6.3, 8, 9.6 als umgesetzt),
README.md („Was die erzeugte Seite kann", „Ohne JavaScript", Testseiten), ARCHITEKTUR.md (Stand, Tabelle 4,
8.10 „Mit dem Raster festgelegt"), AGENTS.md (Aufbau von `fotoalbum.py`, Components, Prüfskripte), DESIGN.md
(Tabelle 8: Großansicht ohne JavaScript), GRUNDANSICHT.md (Stand: B umgesetzt), dieses Dokument (Stand,
Ungeprüftes).

## 16. Prüfen

Zusätzlich zu AGENTS.md und GRUNDANSICHT 12:

- **Prüfskript** `python widgets/raster/pruefen.py` (`--ohne-browser` für den Python-Teil):
  - Python: jeder Fehler aus 3.2 einzeln; Warnung 3.3 und das nicht verwiesene Bild fehlt in der Datei; Album
    ohne `[galerie]`: alle Bilder in Dateireihenfolge, Fuß „N Fotos", keine Warnung; Galerie mit anderer
    Reihenfolge und Unterschrift, auch leer; dieselbe `datei` doppelt in `[[bild]]` ohne Verweis erlaubt, mit
    Verweis Fehler; `id`s und Attribute nach 4.2 und 5.1; `gross-k` je Foto der Galerie in deren Reihenfolge,
    erstes ohne „zurück", letztes ohne „weiter", Panoramen ohne; **jedes Bild genau einmal** (alle
    Base64-Inhalte der Datei gezählt: keiner doppelt, Anzahl = 3 je Foto + 2 je Panorama + Kartenbild); das
    Beispiel aus README.md und die `init`-Ausgabe bauen.
  - Browser (falls Node mit Playwright da ist): mit JavaScript Klick auf ein Foto → `detail` wie 7.3, alte
    Großansicht offen mit Zähler „k / n", blättern überspringt Panoramen, Speichern liefert `name`, Schließen;
    `#gross-k` in der Adresse bleibt wirkungslos. Ohne JavaScript: Klick öffnet `gross-k`, blättern, erstes und
    letztes Foto, Panorama übersprungen, Schließen führt zu `#foto-k` und blendet aus; Laden mit `#gross-k`
    zeigt das Bild; nicht geöffnete große Bilder sind nicht geladen.
  - Danach müssen `widgets/wanderung/pruefen.py`, `widgets/stationen/pruefen.py` und `widgets/karte/pruefen.py`
    weiter bestehen.
- **Bildvergleich mit `main`** (Playwright, pixelweise mit Pillow `ImageChops.difference`): dasselbe Testalbum
  mit dem Stand von `main` und dem neuen bauen; ganze Seite Desktop und Handy, hell und dunkel; Großansicht mit
  JavaScript geöffnet (nach dem Laden des großen Bildes), Desktop und Handy, hell und dunkel. Abweichungen
  begründen oder beheben.
- **Testseite** `python widgets/raster/testseite.py <ordner>` bzw. GitHub Pages `<branch>/raster/`. Fälle:

  | Fall | prüft |
  |---|---|
  | `beispiel` | Hoch-, Quer- und Quadratformat, Unterschriften, Datum, ohne `[galerie]` |
  | `galerie` | `[galerie]` mit anderer Reihenfolge, eigener und leerer Unterschrift, ein nicht verwiesenes Bild |
  | `mit-panorama` | Panorama zwischen Fotos: kein Link, Blättern überspringt es |
  | `eines` | ein einziges Foto: weder „zurück" noch „weiter" |
  | `ohne-text` | ohne Unterschriften und `bilddatum_anzeigen = false`: `alt` „Foto k", kein Datum |
  | `lang` | lange Unterschriften, lange Wörter, viele Fotos |

- Von Hand: Großansicht ohne JavaScript am Desktop und Handy, hell und dunkel (Systemeinstellung), Vergleich mit
  der Großansicht mit JavaScript; Album mit JavaScript: Großansicht öffnen, blättern, speichern, schließen.

## 17. Ungeprüft

- Geprüft in Chrome (Playwright), Desktop- und Handybreite, hell und dunkel:
  - Raster und Großansicht mit JavaScript pixelgleich mit Version 1.9: ganze Seite und Großansicht an zwei Stellen
    (davon eine nach Blättern über ein Panorama), für ein Album nur mit Fotos und Panorama und eines zusätzlich mit
    Stationen und Karte. Damit der Vergleich nicht vom Zeitpunkt abhängt, werden vorher alle Bilder des Rasters
    geladen und dekodiert.
  - Großansicht ohne JavaScript neben der mit JavaScript verglichen (Bild, Passepartout, Text und Knöpfe an
    derselben Stelle); öffnen, blättern, erstes und letztes Foto, Panorama übersprungen, Schließen, Laden mit
    `#gross-k` (Prüfskript).
  - Prüfskript (16) besteht, auch der Browser-Teil; die Prüfskripte von Wanderung, Stationen und Karte bestehen.
- Nicht geprüft: Safari, Firefox, echte Handys; Speicherbedarf ohne JavaScript mit vielen großen Bildern (14);
  `100dvh` mit ein- und ausfahrender Adressleiste am Handy.

