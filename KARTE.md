# KARTE – Das Karten-Widget (Wegpunkte)

**Stand: beschrieben, noch nicht umgesetzt (geplant für Version 1.9).** Die Karte wird als Web Component
`<album-karte>` in `widgets/karte/` umgesetzt. Dabei werden die Datums- und Zahlenformate der Wanderung zu einem
gemeinsamen Teil (`widgets/gemeinsam/format.js`), und die Karte bekommt den einklappbaren Abschnitt
`<album-abschnitt>` der Stationen. Der Implementierungsplan steht in Abschnitt 14, offene Punkte in Abschnitt 13.

Dieses Dokument beschreibt, was das Widget tut und wie es aussieht. Es baut auf dem Grunddesign in
[DESIGN.md](DESIGN.md) auf, auf den Grundsätzen G1–G6 in [SPEC.md](SPEC.md) (heute 6.5 und 6.6) und auf der
Architektur aus Rumpfseite und Web Components in [ARCHITEKTUR.md](ARCHITEKTUR.md). Vorbilder sind
[STATIONEN.md](STATIONEN.md), [PANORAMA.md](PANORAMA.md) und [WANDERUNG.md](WANDERUNG.md).

## 1. Zweck

Die Karte zeigt die Orte, an denen die Fotos entstanden sind, als nummerierte Marken auf einem Kartenbild,
wahlweise als Route verbunden. Darunter steht eine Liste der Wegpunkte mit Text und Datum.

- Wegpunkte sind eine lose Sammlung besuchter Orte. Sie sind bewusst **nicht** mit Stationen, Wanderungen
  oder Halten verknüpft (SPEC 6.4, WANDERUNG 13.3).
- Ein Album hat höchstens eine Karte mit allen `[[wegpunkt]]` in Dateireihenfolge.
- Die Karte bleibt ein **statisches Bild**, wie bisher (SPEC 7, Entscheidung 1). Eine zoom- und verschiebbare
  Karte gibt es nur in der Wanderung.
- Der Umbau ändert weder die `album.toml` (G6) noch das Aussehen (ARCHITEKTUR 2). Neu ist nur: Ohne
  JavaScript ist die Karte nicht zu sehen (G2′, Abschnitt 10.1).

## 2. Begriffe

| Begriff | Bedeutung |
|---|---|
| Wegpunkt | ein `[[wegpunkt]]` mit Koordinate, optional Text und Datum |
| Kartenbild | das beim Bauen aus Kacheln zusammengesetzte JPEG, 1500 × 1000 px |
| Marke | die nummerierte Pille auf dem Kartenbild (DESIGN 5); liegen Wegpunkte fast aufeinander, teilen sie sich eine Marke („2 · 4") |
| Liste | die Wegpunkte mit Nummer, Text und Datum unter dem Kartenbild |
| Route | Linie durch die Wegpunkte in Dateireihenfolge (Luftlinie) |

## 3. Konfiguration

Unverändert gegenüber Version 1.8:

```toml
[karte]
anzeigen = true
art = "route"                 # "route" = Wegpunkte verbunden, "punkte" = einzelne Wegpunkte
zoom = 0                      # 0 = automatisch, sonst 2–18
# kacheln = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
# quelle = "© OpenStreetMap-Mitwirkende"

[[wegpunkt]]
text = "Ankunft in Wyk"       # optional
datum = 2026-07-14            # optional
lat = 54.69250                # Pflicht
lon = 8.56780                 # Pflicht
```

### 3.1 Schlüssel

`[karte]`

| Schlüssel | Standard | Regel |
|---|---|---|
| `anzeigen` | `true` | `false` = keine Karte |
| `art` | `"route"` | `"route"` oder `"punkte"` |
| `zoom` | `0` | `0` = automatisch, sonst 2–18 |
| `kacheln` | OpenStreetMap | Adresse des Kachelservers mit `{z}`, `{x}`, `{y}` |
| `quelle` | `"© OpenStreetMap-Mitwirkende"` | Quellenangabe auf der Karte |

`[[wegpunkt]]`

| Schlüssel | Standard | Regel |
|---|---|---|
| `lat`, `lon` | – | Pflicht; Zahlen im gültigen Bereich |
| `text` | – | optional |
| `datum` | – | optional; Datum wie sonst in der `album.toml` |

Unbekannte Schlüssel an `[[wegpunkt]]` bleiben erlaubt (G6: das war bisher so).

### 3.2 Fehler

Wie bisher (SPEC 4), Abbruch mit Meldung:

- unbekannter Schlüssel oder falscher Typ in `[karte]`
- `art` nicht `"route"` oder `"punkte"`, `zoom` nicht 0 oder 2–18
- `lat`/`lon` fehlen, sind keine Zahlen oder liegen außerhalb des Bereichs
- ungültiges Datum
- Kartenbild konnte nicht geladen werden (mit Hinweis auf `anzeigen = false`)

### 3.3 Was `init` schreibt

Unverändert: `[karte]` mit Standardwerten, Wegpunkte aus den GPS-Daten der Fotos (SPEC 3), sonst ein
auskommentiertes Beispiel.

## 4. Aufbereitung beim Bauen

Was Python heute rechnet, rechnet es weiter (ARCHITEKTUR 5): Zoomstufe, Kartenbild, Lage der Wegpunkte im Bild
und das Zusammenlegen naher Wegpunkte zu einer Marke. Neu ist nur, dass das Ergebnis als JSON statt als HTML
herauskommt.

- Das Kartenbild steht als `<script type="application/octet-stream" data-typ="image/jpeg" id="karte-1">` am
  Ende der Datei (ARCHITEKTUR 3.4), nicht mehr als `<img>`, weil die Ansicht ohne JavaScript es nicht braucht.
- Der Ausschnitt steht im JSON-Block `album-daten` unter dem Schlüssel `karte`.
- Gibt es keine Wegpunkte oder ist `anzeigen = false`, entfallen Abschnitt, Bild, Schlüssel und Component.

### 4.1 Daten

```json
{"version": 1, "bild": "karte-1", "breite": 1500, "hoehe": 1000, "quelle": "© OpenStreetMap-Mitwirkende",
 "route": true,
 "wegpunkte": [{"text": "Ankunft in Wyk", "datum": "2026-07-14", "x": 612.4, "y": 488.0},
               {"x": 701.9, "y": 512.3}],
 "marken": [{"x": 612.4, "y": 488.0, "nr": [1]}, {"x": 701.9, "y": 512.3, "nr": [2, 4]}]}
```

- `breite`, `hoehe`: Maße des Kartenbilds in px; `x`, `y` sind Pixel darin (eine Nachkommastelle).
- `route`: `true` nur bei `art = "route"` und mindestens zwei Wegpunkten; die Linie läuft durch alle
  `wegpunkte` in ihrer Reihenfolge.
- `wegpunkte`: in Dateireihenfolge; die Nummer ist die Stelle in der Liste (ab 1). Leerer `text` und fehlendes
  `datum` fehlen. Koordinaten in Grad stehen nicht im JSON; die Component braucht nur die Bildpixel.
- `marken`: Wegpunkte, die weniger als 40 Kartenpixel auseinanderliegen, teilen sich eine Marke an der Stelle
  des ersten (wie bisher). `nr` sind die Nummern der Wegpunkte.
- Datum als ISO-Text; die Component formatiert es nach SPEC 4 (`14. Juli 2026`).

## 5. Platz auf der Seite

- Ein Abschnitt zwischen Stationen und Wanderungen bzw. Fotos, wie bisher (DESIGN 7).
- Einklappbar über `<album-abschnitt titel="Karte">` (STATIONEN 7): am Desktop offen, am Handy zu.
- Kartenbild und Liste liegen in einem Passepartout über die volle Breite (Rand 28 px, am Handy 12 px). Das
  Passepartout gehört zur Component (`:host`, wie bei der Wanderung, ARCHITEKTUR 8.10).

## 6. Aufbau und Zeichnung

Maße wie in Version 1.8 (CSS `.karte`, `.pin`, `.wegpunkte`, `.wp-*`); sie werden unverändert in die Component
übernommen.

- **Kartenbild:** Seitenverhältnis 3:2, füllt die Breite; Platzhalterfläche, bis das Bild geladen ist.
- **Route:** Linie in „Betont" (`--btn-bg`), 3 px, mit 7 px breitem Rand in `--btn-fg`, runde Ecken; die
  Strichstärke bleibt beim Skalieren gleich.
- **Marke:** Pille 28 px hoch, mindestens 28 px breit, in „Betont", Nummer 14 px fett, 2-px-Ring in `--btn-fg`,
  mittig auf dem Wegpunkt.
- **Quellenangabe:** unten rechts auf dem Bild, 11 px (Kleinst), auf halbdurchsichtigem Weiß, in beiden Modi
  dunkle Schrift.
- **Liste** (nur wenn mindestens ein Wegpunkt Text oder Datum hat): 24 px unter dem Bild, am Handy 16 px;
  Spalten von mindestens 240 px; je Eintrag die Nummer als Marke, daneben Text (15 px) und darunter das Datum
  (13 px, gedämpft). Ohne Text und Datum heißt ein Wegpunkt in Titeln „Wegpunkt n".

## 7. Bedienung

- **Klick auf eine Marke** (nur wenn es die Liste gibt): Der erste Wegpunkt der Marke wird in der Liste
  hervorgehoben (Ring wie heute bei `:target`: 3 px Passepartout, 5 px Textfarbe) und, falls nötig, in den
  sichtbaren Bereich gescrollt. Heute springt die Seite per Anker `#wegpunkt-n` dorthin; im Shadow DOM gibt es
  `:target` nicht, und ein Anker erzeugte einen Eintrag im Verlauf (Entscheidung 3).
- Ein zweiter Klick auf dieselbe Marke oder ein Klick auf eine andere Marke versetzt die Hervorhebung.
- Die Marke hat als Tooltip (`title`) die Titel ihrer Wegpunkte: `2: Ankunft in Wyk – 14. Juli 2026; 4: …`.
- Ohne Liste sind die Marken nicht anklickbar (wie heute).
- Kein Zoomen, kein Verschieben.

## 8. Gemeinsame Teile

### 8.1 `widgets/gemeinsam/format.js` – `window.AlbumFormat`

Die Karte zeigt Daten an und braucht dafür dieselbe Formatierung wie die Wanderung. Wie in STATIONEN 8.4
vorgesehen, wandern die Formate deshalb aus `wanderung.js` in eine gemeinsame Datei:

| Funktion | Beispiel |
|---|---|
| `datum(iso)` | `14. Juli 2026` |
| `zeitraum(von, bis)` | `4. – 6. August 2026` (SPEC 4) |
| `zahl(wert, stellen)` | `2.093`, `4,7` |
| `km(m)`, `meter(m)`, `dauer(s)` | `4,7 km`, `825 m`, `2:53 h` |

Die Wanderung wird darauf umgestellt; ihr Aussehen bleibt pixelgleich (Bildvergleich, Schritt 2). Python und
JavaScript formatieren Daten damit an je genau einer Stelle (ARCHITEKTUR 5: beide gegeneinander prüfen; das
übernimmt das Prüfskript, 15).

### 8.2 Schon vorhanden und mitbenutzt

- `einbettung.js`: Kartenbild per `id` (`AlbumEinbettung.bildUrl`).
- `zeichnen.js`: `esc` für Texte.
- `<album-abschnitt>`: Einklappen.
- `--karte-filter` (ARCHITEKTUR 8.10): dunkelt im Dunkelmodus das Kartenbild ab. Die eigene Regel in
  `dark_css()` für `.karte-bild>img` entfällt.

### 8.3 Bewusst nicht gemeinsam

- **Kartenansicht der Wanderung** (Kacheln, Zoomstufen, Verschieben, Knöpfe): Die Karte bleibt statisch
  (Entscheidung 1). Würde sie später zoombar, wäre das der Anlass, die Kartenansicht aus `wanderung.js`
  herauszulösen.
- **Marken:** Die Karte zeigt Nummern (28 px), die Wanderung Symbole (30 px, feste Farben auf der Karte,
  WANDERUNG 7.2), die Zeitleiste Symbole mit eigenem Ring. Eine gemeinsame Marke hätte mehr Varianten als
  gemeinsame Regeln.

## 9. Schnittstellen

### 9.1 `<album-karte>`

| | |
|---|---|
| Datei | `widgets/karte/karte.js`, braucht aus `widgets/gemeinsam/` `einbettung.js`, `zeichnen.js`, `format.js` |
| Element | `<album-karte>` |
| Eingabe | Eigenschaft `daten` (4.1); im Album gesetzt aus `album-daten`, Schlüssel im Attribut `data-daten` |
| Inhalt | keiner (10.1) |
| Bilddaten | `daten.bild` ist die `id` eines `<script>`- oder `<img>`-Elements der Seite |
| Farben | `--fg`, `--muted`, `--mat`, `--mat-shadow`, `--btn-bg`, `--btn-fg`; `--karte-filter` dunkelt das Kartenbild ab |
| Schrift | `--album-schrift`, Standard: die Schrift der Umgebung |
| Ereignisse | keine |
| Zustand | Attribut `aktiv`, sobald das Widget läuft |

### 9.2 Im Album

```html
<album-abschnitt titel="Karte"><album-karte data-daten="karte"></album-karte></album-abschnitt>
```

`KOMPONENTEN_BRAUCHEN` bekommt `"karte": ["zeichnen", "format"]`, die Wanderung zusätzlich `format`.

Auf einer fremden Seite bindet man `einbettung.js`, `zeichnen.js`, `format.js` und `karte.js` ein, stellt das
Kartenbild als `<script type="application/octet-stream" data-typ="image/jpeg" id="…">` auf die Seite und setzt
`daten`.

## 10. Allgemeines

### 10.1 Ohne JavaScript

- Von der Karte ist nichts zu sehen, auch nicht die Pille (G2′, ARCHITEKTUR 4).
- Der Hinweis unter dem Kopf (STATIONEN 10.1) nennt die Karte mit: „… es fehlen aber die Karte." bzw. „… es
  fehlen aber die Stationen und die Karte."
- Folge: Ohne JavaScript bleiben nur Kopf, Hinweis, Fotoraster und Fuß. Das ist schon fast G2′; es fehlt nur
  noch die Großansicht ohne JavaScript (ARCHITEKTUR 3.1), die mit der Großansicht-Component kommt.
- `klappbar()` und die Checkbox-Regeln (`.klapp*`) werden nicht mehr gebraucht und entfallen. Damit ist
  SPEC 7 „Einklappen per Checkbox" erledigt.

### 10.2 Hell und Dunkel

Nur Farben aus DESIGN 2 über CSS-Variablen. Im Dunkeln wird nur das Kartenbild über `--karte-filter`
abgedunkelt; Route, Marken und Quellenangabe bleiben wie bisher.

### 10.3 Abgrenzung

- Keine Verbindung zu Stationen, Wanderungen oder Fotos.
- Keine GPX-Route auf dieser Karte (SPEC 9.2; dafür gibt es die Wanderung).
- Keine neuen Schlüssel.

### 10.4 Grundsätze

- **G1:** Kartenbild, Code und Daten stecken in der Datei; die fertige Seite lädt keine Kacheln.
- **G2′:** Ohne JavaScript nichts, dafür der Hinweis (10.1).
- **G3:** Die Wegpunkte sind bewusst konfiguriert (SPEC 1); im JSON stehen nur Bildpixel, keine Grad.
- **G6:** `[karte]` und `[[wegpunkt]]` unverändert.

## 11. Entscheidungen

Festlegungen nach dem Vorbild der vorhandenen Widgets (ARCHITEKTUR 8.10). Vorschläge, die der Nutzer vor der
Umsetzung bestätigen soll, sind 1–5.

1. **Statisch bleiben:** Die Karte bleibt ein fertiges Bild ohne Zoom (Aussehen bleibt, ARCHITEKTUR 2).
   Alternative: die Kartenansicht der Wanderung herauslösen und die Karte zoombar machen; das wäre eine neue
   Funktion mit größeren Dateien (Kacheln je Zoomstufe) und einem Umbau der Wanderung.
2. **Python rechnet die Marken** (Lage im Bild, Zusammenlegen naher Wegpunkte), die Component zeichnet nur
   (ARCHITEKTUR 5).
3. **Klick auf eine Marke** hebt den Eintrag in der Liste hervor und scrollt bei Bedarf hin, statt per Anker zu
   springen (7).
4. **`format.js`** als gemeinsamer Teil, Wanderung darauf umstellen (8.1).
5. **`klappbar()` entfällt**, beide Abschnitte klappen per `<album-abschnitt>` (10.1).
6. **Kartenbild als `<script>`-Block** mit `id` `karte-1` (ARCHITEKTUR 3.4, 8.10).

## 12. Ungeprüft

Nach der Umsetzung hier eintragen, was geprüft ist und was nicht.

## 13. Offene Punkte

- Entscheidungen 1–5 sind Vorschläge; der Nutzer kann sie vor der Umsetzung ändern.
- Abruf echter OpenStreetMap-Kacheln bleibt ungeprüft (SPEC 8); getestet wird mit dem lokalen Kachelserver.

## 14. Implementierungsplan

Branch `feat/karte`. Jeder Schritt ist ein eigener Commit (AGENTS.md, Git) und wird vor dem nächsten geprüft.

**Schritt 1 – Beschreibung.** Dieses Dokument. Verweise in AGENTS.md und ARCHITEKTUR.md (Stand).

**Schritt 2 – `format.js`, Wanderung umstellen.**

- Vorher: Bildschirmfotos des ganzen Wanderungs-Widgets (`bergfex`, `mehrtaegig`, `nur-rte`; Desktop und Handy,
  hell und dunkel) mit Playwright.
- `widgets/gemeinsam/format.js` (8.1) anlegen; `wanderung.js` benutzt es statt eigener Funktionen.
- `KOMPONENTEN_BRAUCHEN["wanderung"]` um `format` ergänzen.
- Nachher: dieselben Bildschirmfotos, pixelweise verglichen. `widgets/wanderung/pruefen.py` und
  `widgets/stationen/pruefen.py` müssen bestehen.

**Schritt 3 – Aufbereitung in Python.**

- `karte_daten(cfg, zwischenspeicher=True)` neben `karte_html`: dieselben Prüfungen, liefert den Ausschnitt
  (4.1) und das Kartenbild als Base64 oder `None`. Die Marken-Berechnung wandert aus `karte_html` hierher.
- `karte_rendern` und `kachel_laden` bekommen `zwischenspeicher` durchgereicht (Testseite mit lokalem
  Kachelserver, wie bei der Wanderung).
- Noch nicht in `cmd_build` benutzt.

**Schritt 4 – `<album-karte>` mit Testseite.**

- `widgets/karte/karte.js` nach dem Muster von `stationen.js` und `wanderung.js`: Shadow DOM, `daten`-Eigenschaft
  (auch vor `customElements.define` gesetzt), Attribut `aktiv`, Passepartout am `:host`.
- `widgets/karte/testdaten/faelle.toml` (synthetisch, eingecheckt) mit den Fällen aus Abschnitt 15; die
  Testseite `widgets/karte/testseite.py` bereitet sie mit `karte_daten` auf und holt die Kacheln vom lokalen
  Kachelserver der Wanderung.
- Beispielalbum der Testseite: Stationen, Karte und Fotos.

**Schritt 5 – Anschluss im Album, Version 1.9.**

- `cmd_build`: `karte_daten` statt `karte_html`; `widget_daten["karte"]`, Komponenten `abschnitt` und `karte`;
  Kartenbild als `<script>`-Block; HTML nach 9.2 an `%%KARTE%%`; „die Karte" im Hinweis ohne JavaScript.
- Entfernen: `karte_html`, `wp_titel`, `klappbar`; aus `CSS` die Regeln `.klapp*`, `.karte*`, `.route*`, `.pin`,
  `.wp-*`, `.wegpunkte*`, `.quelle`; aus `dark_css()` die Regel für `.karte-bild>img`. Neu im CSS:
  `album-karte:not(:defined)`.
- `VERSION = "1.9"`, SPEC.md und README.md im selben Commit (AGENTS.md Regel 10).
- Vergleich mit Version 1.8: dasselbe Testalbum (Stationen, Karte mit Route und Liste, Fotos) mit beiden Ständen
  bauen, Bildschirmfotos der ganzen Seite pixelweise vergleichen (Desktop offen; Handy mit aufgeklappter Karte;
  hell und dunkel); dazu ein Album mit `art = "punkte"` ohne Liste.

**Schritt 6 – Prüfskript.**

- `widgets/karte/pruefen.py` nach dem Muster der anderen, Exit-Code 1 bei Fehlern:
  - Python: Datenformat 4.1, Marken nah beieinanderliegender Wegpunkte, `route` bei einem Wegpunkt, alle Fehler
    aus 3.2, `anzeigen = false`, Album ohne Wegpunkte, Hinweis mit Stationen und Karte, das Beispiel aus
    README.md baut (lokaler Kachelserver statt OpenStreetMap).
  - Datumsformat Python gegen JavaScript (`datum_text`/`zeitraum_text` gegen `AlbumFormat`), wenn Node da ist.
  - Browser (Playwright): Anzahl der Marken und Listeneinträge, Klick auf eine Marke hebt den Eintrag hervor,
    ohne Liste keine Klicks, Startzustand des Abschnitts, ohne JavaScript weder Pille noch Abstand.
- Workflow „Testseiten": `python widgets/karte/pruefen.py --ohne-browser` ergänzen.

**Schritt 7 – Beschreibungen nachziehen.**

- SPEC.md: G2 (nur noch Kopf, Raster, Unterschriften, Hell/Dunkel), 6.5, 6.6 kurz fassen mit Verweis hierher,
  7 (Checkbox-Entscheidung erledigt), 8.
- README.md: „Was die erzeugte Seite kann", Ohne JavaScript.
- ARCHITEKTUR.md: Stand, Tabelle 4, 8.10 („Mit der Karte festgelegt": `format.js`), 9.
- DESIGN.md: Tabelle 8.
- WANDERUNG.md: 15.3 (`format.js`).
- AGENTS.md: Aufbau von `fotoalbum.py`, Liste der Components und Prüfskripte, Regel 2, Prüfen (Einklappen).
- Dieses Dokument: Stand, Abschnitt 12.

## 15. Prüfen

Zusätzlich zu den Prüfungen in AGENTS.md:

- Prüfskript `python widgets/karte/pruefen.py` (Schritt 6), nach jeder Änderung an Karte oder `format.js`;
  nach Änderungen an `format.js` auch `widgets/wanderung/pruefen.py`.
- Testseite: `python widgets/karte/testseite.py <ordner>` oder auf GitHub Pages unter `<branch>/karte/`.
  Kacheln vom lokalen Kachelserver der Wanderung (erfundene Landschaft mit Aufschrift `z/x/y`). Testfälle:

  | Fall | prüft |
  |---|---|
  | `route` | mehrere Wegpunkte als Route, Text und Datum, Liste |
  | `punkte` | `art = "punkte"`: keine Linie |
  | `einer` | ein Wegpunkt: Zoomstufe 12, keine Linie |
  | `nah` | Wegpunkte fast an derselben Stelle: gemeinsame Marke „2 · 4" |
  | `ohne-liste` | weder Text noch Datum: keine Liste, Marken nicht anklickbar |
  | `fester-zoom` | `zoom = 9` statt automatisch |
  | `lang` | lange Texte, lange Wörter, viele Wegpunkte |

- Aussehen gleich wie Version 1.8 (Bildvergleich, Schritt 5); Desktop und Handy, hell und dunkel.
- Ohne JavaScript: weder Pille noch Karte noch zusätzlicher Abstand, dafür der Hinweis.
- Beispielalbum: Stationen und Karte einklappen, Startzustand Desktop (offen) und Handy (zu).
- Wanderung unverändert (Bildvergleich, Schritt 2).
