# STATIONEN – Das Stationen-Widget (Zeitleiste)

**Stand: umgesetzt (Version 1.8)** als Web Component `<album-stationen>` in `widgets/stationen/`. Dabei sind
zwei gemeinsame Teile entstanden, die auch andere Widgets benutzen: die Zeitleiste
(`widgets/gemeinsam/zeitleiste.js`, samt `zeichnen.js`) und der einklappbare Abschnitt `<album-abschnitt>`
(`widgets/abschnitt/`). Der Implementierungsplan (Abschnitt 14) ist abgearbeitet; was geprüft ist, steht in
Abschnitt 12, offene Punkte in Abschnitt 13.

Dieses Dokument beschreibt, was das Widget tut und wie es aussieht. Es baut auf dem Grunddesign in
[DESIGN.md](DESIGN.md) auf, auf den Grundsätzen G1–G6 in [SPEC.md](SPEC.md) (heute 6.4 und 6.5) und auf der
Architektur aus Rumpfseite und Web Components in [ARCHITEKTUR.md](ARCHITEKTUR.md). Vorbilder sind
[PANORAMA.md](PANORAMA.md) und [WANDERUNG.md](WANDERUNG.md).

## 1. Zweck

Stationen erzählen den Ablauf einer Reise als Text, z. B. was an welchem Tag unternommen wurde oder wo man
gewohnt hat. Sie stehen als senkrechte Zeitleiste zwischen Kopf und Karte.

- Stationen haben keine Koordinaten und sind bewusst **nicht** mit Wegpunkten, Karte oder Wanderungen
  verknüpft (SPEC 6.4, WANDERUNG 13.3).
- Ein Album hat höchstens eine Zeitleiste; sie enthält alle `[[station]]` in Dateireihenfolge.
- Der Umbau auf eine Web Component ändert weder die `album.toml` (G6) noch das Aussehen (ARCHITEKTUR 2,
  „Aussehen bleibt"). Neu ist nur: Ohne JavaScript sind die Stationen nicht zu sehen (G2′, Abschnitt 10.1).

## 2. Begriffe

| Begriff | Bedeutung |
|---|---|
| Station | ein `[[station]]`-Block mit Name, Text und Symbol |
| Zeitleiste | die senkrechte Linie mit einer Marke je Eintrag; gemeinsamer Baustein von Stationen und der „Unterwegs"-Liste der Wanderung |
| Marke | der runde Punkt bzw. das Symbol auf der Linie (DESIGN 5) |
| Abschnitt | ein einklappbarer Bereich der Seite mit einer Pille als Kopf (heute Stationen und Karte, später auch Wanderungen) |

## 3. Konfiguration

Unverändert gegenüber Version 1.7:

```toml
[[station]]                   # optional: Zeitleiste zwischen Kopf und Karte
name = "Ferienwohnung"        # frei, z. B. "Tag 1" oder ein Datum
text = "Dorfstraße 1 in Musterdorf"
symbol = "haus"               # optional: punkt (Standard), start, haus, tasse, berg, bett, flagge, kamera

[[station]]
name = "Tag 1"
text = "Wanderung zum See"
```

### 3.1 Schlüssel

| Schlüssel | Standard | Regel |
|---|---|---|
| `name` | – | frei; `name` oder `text` muss gefüllt sein |
| `text` | – | frei; `name` oder `text` muss gefüllt sein |
| `symbol` | `punkt` | ein Name aus der gemeinsamen Symbol-Tabelle (`widgets/gemeinsam/symbole.js`); Groß- und Kleinschreibung egal |

Werte werden wie bisher in Text umgewandelt und an den Rändern von Leerzeichen befreit. Unbekannte Schlüssel
an `[[station]]` bleiben erlaubt (G6: das war bisher so).

### 3.2 Fehler

Wie bisher (SPEC 4), Abbruch mit Meldung:

- Station ohne `name` und ohne `text`: `Station n: 'name' oder 'text' muss angegeben sein.`
- unbekanntes Symbol: `Station n: unbekanntes Symbol '…'. Verfügbar: …`

### 3.3 Was `init` schreibt

Unverändert: zwei auskommentierte Beispiel-Stationen mit Erklärung und der Liste der Symbole.

## 4. Aufbereitung beim Bauen

- `fotoalbum.py` prüft die Stationen (3.2) und legt sie im JSON-Block `album-daten` unter dem Schlüssel
  `stationen` ab. Das HTML der Zeitleiste schreibt der Bau nicht mehr; das macht die Component.
- `symbol` steht immer im JSON, auch beim Standard `punkt` (bereits kleingeschrieben und geprüft).
- Leere `name` oder `text` fehlen im JSON.
- Gibt es keine Station, entfällt der Abschnitt samt Schlüssel und Component.

### 4.1 Daten

```json
{"version": 1,
 "eintraege": [{"name": "Ferienwohnung", "text": "Dorfstraße 1 in Musterdorf", "symbol": "haus"},
               {"name": "Tag 1", "text": "Wanderung zum See", "symbol": "punkt"},
               {"text": "Abreise", "symbol": "punkt"}]}
```

Texte stehen roh im JSON; die Component maskiert sie beim Darstellen. Ein unbekannter Symbolname (nur auf fremden
Seiten denkbar) wird als Punkt gezeichnet, wie bei der Wanderung (WANDERUNG 15.2).

## 5. Platz auf der Seite

- Ein Abschnitt zwischen Kopf und Karte, wie bisher (DESIGN 7).
- Der Abschnitt ist einklappbar (Abschnitt 7): Kopf ist eine Pille „Stationen" mit Pfeil, darunter die
  Zeitleiste. Am Desktop offen, am Handy zu.
- Die Zeitleiste liegt direkt auf dem Grund der Seite, **nicht** in einem Passepartout (sie zeigt kein Bild,
  DESIGN 5). Höchstens 720 px breit (Lesetext, DESIGN 4), mittig.

## 6. Aufbau und Zeichnung

Maße wie in Version 1.7 (CSS `.zeitleiste`, `.zl-*`); sie werden unverändert in die Zeitleiste übernommen.

| | Desktop | Handy (bis 700 px) |
|---|---|---|
| Linie | 2 px, „Linie" (`--linie`), 14 px vom linken Rand der Liste | gleich |
| Abstand Linie → Text | 30 px | 24 px |
| Abstand zwischen Einträgen | 20 px | 16 px |
| Name (über dem Text) | 13 px fett, gedämpft | gleich |
| Text | 16 px, Zeilenhöhe 1,45 (Lesetext) | 15 px |

- **Marke `punkt`:** gefüllter Kreis 12 px in Textfarbe (`--fg`).
- **Marke mit Symbol:** runde Marke 28 px in „Betont" (`--btn-bg`, `--btn-fg`), darin das Symbol 14 px mit
  Strichstärke 2,4.
- Jede Marke hat einen Ring von 4 px in der Farbe des Grundes, damit die Linie dahinter unterbrochen wirkt.
- Nach dem letzten Eintrag endet die Linie.
- Lange Wörter brechen um (DESIGN 3).
- Kein Eintrag ist anklickbar; es gibt keine Auswahl.

## 7. Einklappen: `<album-abschnitt>`

Heute klappt eine unsichtbare Checkbox den Abschnitt ohne JavaScript ein und aus (SPEC 6.5, `klappbar()`). Der
Grund dafür war G2. Die Stationen brauchen künftig ohnehin JavaScript (G2′); das Einklappen übernimmt deshalb
eine eigene, kleine Component `<album-abschnitt>` (ARCHITEKTUR 9). Sie ist ein gemeinsamer Teil: Karte und
Wanderungen bekommen sie, sobald sie Components bzw. angeschlossen sind (WANDERUNG 15.6).

- **Kopf:** Pille 44 px hoch mit dem Titel aus dem Attribut `titel` und einem Pfeil (16 px). Text 15 px, am
  Handy 14 px, gedämpft, 1 px Rand in „Gedämpft". Aussehen wie `.klapp-kopf` heute.
- **Inhalt:** das Kind-Element (Slot), volle Breite, 28 px unter der Pille, am Handy 20 px.
- **Pfeil:** zeigt bei geschlossenem Abschnitt nach unten, bei offenem nach oben; er dreht sich in 0,2 s.
- **Startzustand:** am Desktop offen, am Handy zu (DESIGN 6). Bis zum ersten Klick folgt der Zustand der
  Fensterbreite (wie heute). Nach dem ersten Klick bleibt die Wahl des Nutzers, auch wenn die Fensterbreite über
  700 px wechselt (Entscheidung 6). Der Zustand wird nicht gemerkt.
- **Zustand nach außen:** Attribut `offen`. Wer es von außen setzt oder entfernt, öffnet bzw. schließt den
  Abschnitt; das gilt dann wie ein Klick.
- Kein Ereignis. Ein Widget im zugeklappten Abschnitt hat keine Größe; es muss damit umgehen (so bereits die
  Wanderung, WANDERUNG 15.4 Nr. 12).
- Ohne JavaScript ist das Element unbekannt; es und sein Inhalt sind dann ausgeblendet
  (`album-abschnitt:not(:defined){display:none}` im CSS des Rumpfs), damit kein leerer Abstand im Spaltenlayout
  der Seite entsteht.

Die Karte behielt bis zu ihrem eigenen Umbau die Checkbox-Lösung (`klappbar()`). Seit Version 1.9 klappt auch
sie per `<album-abschnitt>`, und `klappbar()` ist entfallen (KARTE.md 10.1).

## 8. Gemeinsame Teile

Ziel: Was Stationen und Wanderung gleich zeichnen, steht nur an einer Stelle. Grundlage ist der Vergleich mit
der „Unterwegs"-Liste der Wanderung (WANDERUNG 10), die schon heute eine Zeitleiste ist.

### 8.1 `widgets/gemeinsam/zeichnen.js` – `window.AlbumZeichnen`

Kleine Hilfen, die heute in `wanderung.js` stecken und die Stationen ebenso brauchen:

| Funktion | Zweck |
|---|---|
| `esc(text)` | Text für HTML maskieren |
| `svg(inhalt, groesse, strich)` | Symbol-SVG 24 × 24 in `currentColor` (DESIGN 5) |
| `symbol(name, groesse, strich)` | SVG aus der Symbol-Tabelle (`window.AlbumSymbole`); `null`, wenn der Name `punkt`, unbekannt oder die Tabelle nicht da ist |

`symbole.js` bleibt reine Tabelle, weil `fotoalbum.py` sie als JSON liest (WANDERUNG Entscheidung 10).

### 8.2 `widgets/gemeinsam/zeitleiste.js` – `window.AlbumZeitleiste`

Der Baustein „Zeitleiste" für das Shadow DOM einer Component:

- `AlbumZeitleiste.CSS`: das CSS der Liste (Abschnitt 6). Varianten über CSS-Variablen am Host:

  | Variable | Stationen | Wanderung „Unterwegs" |
  |---|---|---|
  | `--zl-grund` (Ring um die Marken) | Grund der Seite `--bg` | Passepartout `--mat` |
  | `--zl-marke` (Größe der Symbol-Marke) | 28 px | 30 px |
  | `--zl-einzug` (Linie → Text) | 30 px, Handy 24 px | 46 px (Marke 30 px plus 16 px) |

- `AlbumZeitleiste.eintrag({symbol, punkt, oben, text, rechts})` liefert ein `<li>`:
  - `symbol`: Name aus der Symbol-Tabelle.
  - `punkt`: wie `punkt` aussieht, `"klein"` (Stationen: 12-px-Kreis) oder `"marke"` (Wanderung: Marke mit
    kleinem Punkt).
  - `oben`: kleine Zeile darüber (Stationen: Name; Wanderung: `km · Höhe`), `text`: Hauptzeile,
    `rechts`: optionales HTML rechts (Wanderung: kleines Passepartout mit Foto).
- Auswahl (fetter Text, oranger Ring) bleibt Sache der Wanderung, per Klasse `an` am `<li>`; die Zeitleiste
  bringt dafür nur die Regel mit, die Farbe kommt von der Wanderung.

Die Wanderung wird im selben Zug auf diesen Baustein umgestellt. Ihr Aussehen ändert sich dabei nicht; geprüft
wird das mit einem Bildvergleich vorher/nachher (14, Schritt 2).

### 8.3 `<album-abschnitt>`

Siehe Abschnitt 7. Eine eigene Component, weil der Rumpf sie für mehrere Widgets braucht und sie auf fremden
Seiten unabhängig von den Stationen nutzbar ist.

### 8.4 Bewusst nicht gemeinsam

- Datums- und Zahlenformate (`datum`, `zeitraum`, `zahl` in `wanderung.js`): Die Stationen brauchen keine.
  Sie wandern nach `widgets/gemeinsam/`, sobald ein zweites Widget sie braucht (Karte mit Wegpunkt-Daten,
  Großansicht).
- `panorama.js` bleibt unverändert; es hat nur zwei eigene Symbole.

## 9. Schnittstellen

### 9.1 `<album-stationen>`

| | |
|---|---|
| Datei | `widgets/stationen/stationen.js`, braucht `widgets/gemeinsam/symbole.js`, `zeichnen.js`, `zeitleiste.js` |
| Element | `<album-stationen>` |
| Eingabe | Eigenschaft `daten` (4.1); im Album gesetzt aus `album-daten`, Schlüssel im Attribut `data-daten` |
| Inhalt | keiner (10.1) |
| Bilddaten | keine |
| Farben | `--fg`, `--muted`, `--bg`, `--btn-bg`, `--btn-fg`, `--linie`; `--zl-grund` am Element überschreibbar, wenn der Grund der fremden Seite nicht `--bg` ist |
| Schrift | `--album-schrift`, Standard: die Schrift der Umgebung |
| Ereignisse | keine |
| Zustand | Attribut `aktiv`, sobald das Widget läuft |

### 9.2 `<album-abschnitt>`

| | |
|---|---|
| Datei | `widgets/abschnitt/abschnitt.js`, braucht nichts |
| Element | `<album-abschnitt titel="…">` |
| Eingabe | Attribut `titel` (Text der Pille) |
| Inhalt | ein Widget-Element (Slot) |
| Farben | `--muted` |
| Schrift | `--album-schrift` |
| Ereignisse | keine |
| Zustand | Attribut `offen` (lesen und setzen), Attribut `aktiv`, sobald es läuft |

### 9.3 Im Album

```html
<album-abschnitt titel="Stationen"><album-stationen data-daten="stationen"></album-stationen></album-abschnitt>
```

`KOMPONENTEN_BRAUCHEN` bekommt `"stationen": ["symbole", "zeichnen", "zeitleiste"]`; die Wanderung zusätzlich
`zeichnen` und `zeitleiste`. `abschnitt` wird wie eine Component eingebunden, sobald das Album einen Abschnitt
mit Component hat.

Auf einer fremden Seite bindet man `symbole.js`, `zeichnen.js`, `zeitleiste.js` und `stationen.js` ein (dazu
nach Wunsch `abschnitt.js`) und setzt `daten`.

## 10. Allgemeines

### 10.1 Ohne JavaScript

- Von den Stationen ist nichts zu sehen, auch nicht die Pille (G2′, ARCHITEKTUR 4). Die Elemente nehmen keinen
  Platz ein (7).
- Der Hinweis auf fehlendes JavaScript (ARCHITEKTUR 3.2) erscheint, weil das Album jetzt einen Teil hat, der
  ohne JavaScript fehlt. Er wird mit den Stationen eingeführt:
  - Wortlaut: „JavaScript ist ausgeschaltet. Die Fotos sind vollständig zu sehen, es fehlen aber die
    Stationen." Die fehlenden Teile nennt der Bau; später z. B. „… die Stationen und die Wanderung."
  - Aussehen: Pille (DESIGN 5, Angabe) unter dem Kopf, mittig, 15 px, am Handy 13 px, gedämpft; mehrzeilig
    mit abgerundeten Enden statt ganz runder Form, falls der Text umbricht.
  - Steht in `<noscript>` direkt unter `<header>`.
- Heutige G2 listet die Stationen nicht unter dem, was ohne JavaScript da sein muss (SPEC 1); die Änderung
  widerspricht G2 also nicht.

### 10.2 Hell und Dunkel

Nur Farben aus DESIGN 2 über CSS-Variablen; die dunklen Werte kommen wie bisher von außen (`DARK_VARS`). Neue
Farben gibt es nicht.

### 10.3 Abgrenzung

- Keine Koordinaten, keine Verbindung zu Wegpunkten oder Halten (1).
- Keine Fotos an Stationen, keine Datumsangabe, kein Klick, keine Auswahl. Wer das braucht, nimmt eine
  Wanderung.
- Keine neuen Schlüssel.

### 10.4 Grundsätze

- **G1:** Code und Symbole stecken in der Datei.
- **G2′:** Ohne JavaScript nichts, dafür der Hinweis (10.1).
- **G3:** Keine Metadaten betroffen.
- **G6:** `[[station]]` unverändert; jede gültige `album.toml` baut weiter und zeigt dieselben Stationen.

## 11. Entscheidungen

Festlegungen nach dem Vorbild der vorhandenen Widgets (ARCHITEKTUR 8.10). 5–8 waren Vorschläge; der Nutzer hat
sie vor der Umsetzung bestätigt („Passt so").

1. **Format und Aussehen bleiben** (G6, ARCHITEKTUR 2).
2. **Ohne JavaScript nichts** (G2′, ARCHITEKTUR 4); entschieden vom Nutzer mit der Architektur.
3. **Daten:** Schlüssel `stationen`, `version: 1`, Symbol nur als Name (wie Wanderung, Entscheidung 10 dort).
4. **Kein Passepartout:** Die Zeitleiste zeigt kein Bild und liegt wie bisher auf dem Grund (DESIGN 5).
5. **Gemeinsame Zeitleiste** für Stationen und „Unterwegs" (8.2), samt Umstellung der Wanderung.
6. **Einklappen per Component `<album-abschnitt>`** (7); Startzustand folgt der Breite bis zum ersten Klick,
   danach bleibt die Wahl. Bisher sprang der Zustand beim Wechsel über 700 px immer um (SPEC 6.5).
7. **Hinweis ohne JavaScript:** Wortlaut und Aussehen wie in 10.1 (ARCHITEKTUR 3.2 und 8.10 ließen das offen).
8. **Karte bleibt vorerst bei `klappbar()`**, bis sie selbst eine Component wird.

## 12. Ungeprüft

- Geprüft in Chrome (Playwright), Desktop- und Handybreite, hell und dunkel, ohne JavaScript:
  - Stationen im Album pixelgleich mit Version 1.7 (Desktop offen; Handy aufgeklappt; hell und dunkel).
  - Wanderung „Unterwegs" und das ganze Wanderungs-Widget nach der Umstellung auf die gemeinsame Zeitleiste
    pixelgleich mit vorher (Fälle `bergfex`, `mehrtaegig`, `nur-rte`).
  - `<album-abschnitt>`: Startzustand, Klick, Wechsel der Fensterbreite vor und nach einem Klick, Attribut
    `offen` von außen.
  - Prüfskript (15) besteht, auch der Browser-Teil.
- Nicht geprüft: Safari, Firefox, echte Handys; Tastaturbedienung der Pille (G5, keine Anforderung).

## 13. Offene Punkte

- Ob die Wanderung beim Anschluss (WANDERUNG 15.6) in `<album-abschnitt>` steht, wird dort festgelegt; der
  Abschnitt ist dafür vorbereitet.

## 14. Implementierungsplan

Branch `feat/stationen`. Jeder Schritt ist ein eigener Commit (AGENTS.md, Git) und wird vor dem nächsten
geprüft.

**Schritt 1 – Beschreibung.** Dieses Dokument. Verweise in AGENTS.md und ARCHITEKTUR.md (Stand).

**Schritt 2 – Gemeinsame Hilfen und Zeitleiste, Wanderung umstellen.**

- Vorher: Bildschirmfotos der Wanderungs-Testfälle (`bergfex`, `mehrtaegig`; Desktop und Handy, hell und dunkel)
  mit Playwright, Bereich „Unterwegs".
- `widgets/gemeinsam/zeichnen.js` (8.1) und `widgets/gemeinsam/zeitleiste.js` (8.2) anlegen.
- `wanderung.js`: `esc`, `svg`, `symbolHtml` und das CSS der Liste durch die gemeinsamen Teile ersetzen;
  `listeBauen` erzeugt die `<li>` mit `AlbumZeitleiste.eintrag`.
- `KOMPONENTEN_BRAUCHEN["wanderung"]` um `zeichnen`, `zeitleiste` ergänzen; die Testseite der Wanderung nutzt das
  automatisch über `komponenten_js`.
- Nachher: dieselben Bildschirmfotos, pixelweise verglichen (Pillow `ImageChops.difference`); Abweichungen
  begründen oder beheben. `python widgets/wanderung/pruefen.py` muss bestehen.

**Schritt 3 – `<album-stationen>` mit Testseite.**

- `widgets/stationen/stationen.js` nach dem Muster von `wanderung.js`: Shadow DOM, `daten`-Eigenschaft (auch vor
  `customElements.define` gesetzt), Attribut `aktiv`, Schrift über `--album-schrift`, `:host` mit
  `--zl-grund: var(--bg)`.
- `fotoalbum.py`: `stationen_daten(cfg)` neben `stationen_html` (prüft wie bisher, liefert 4.1 oder `None`);
  noch nicht in `cmd_build` benutzt.
- `widgets/stationen/testdaten/faelle.toml` (eingecheckt, synthetisch) mit den Fällen aus Abschnitt 15; die
  Testseite `widgets/stationen/testseite.py` liest sie über `stationen_daten`, damit auch die Aufbereitung
  geprüft wird.
- Geplant war, auf jeder Fallseite die bisherige Darstellung aus `stationen_html` zum Vergleich zu zeigen. Bei
  der Umsetzung ersetzt durch den Bildvergleich in Schritt 5, der genauer ist.

**Schritt 4 – `<album-abschnitt>`.**

- `widgets/abschnitt/abschnitt.js` (7, 9.2).
- In der Testseite der Stationen ein Fall „im Abschnitt"; Startzustand Desktop offen, Handy zu, Klick, Attribut
  `offen` von außen, Fensterbreite über 700 px vor und nach einem Klick.

**Schritt 5 – Anschluss im Album, Version 1.8.**

- `cmd_build`: `stationen_daten` statt `stationen_html`; `widget_daten["stationen"]`, Komponenten `abschnitt` und
  `stationen`; HTML nach 9.3 an `%%STATIONEN%%`.
- `stationen_html` und die Regeln `.zeitleiste`, `.zl-*` aus `CSS` entfernen; `klappbar()` und `.klapp*` bleiben
  für die Karte. Neu im CSS: `:not(:defined)` für `album-abschnitt` und `album-stationen` (7) und der Hinweis
  ohne JavaScript (10.1).
- `<noscript>`-Hinweis in `TEMPLATE` (Platzhalter `%%HINWEIS%%`), gefüllt nur, wenn Stationen da sind.
- `VERSION = "1.8"`.
- Vergleich mit Version 1.7: dasselbe Testalbum mit beiden Ständen bauen, Bildschirmfotos des Stationen-
  Abschnitts pixelweise vergleichen (Desktop offen; Handy aufgeklappt; hell und dunkel).
- Beispielalbum der Testseite: Stationen, ein paar Fotos und eine Karte (lokaler Kachelserver wie bei der
  Wanderung), damit beide Arten des Einklappens nebeneinander zu sehen sind.
- `stationen_html` entfällt.

**Schritt 6 – Prüfskript.**

- `widgets/stationen/pruefen.py` nach dem Muster von `widgets/wanderung/pruefen.py`, Exit-Code 1 bei Fehlern:
  - Python: Datenformat 4.1, beide Fehler aus 3.2, Großschreibung im Symbol, Zahlen als Name, leere Felder,
    Album ohne Stationen (kein Abschnitt, keine Component, kein Hinweis), das Beispiel aus README.md baut.
  - Browser (falls Node mit Playwright da ist): Anzahl der Einträge und Symbole, Startzustand des Abschnitts an
    Desktop und Handy, Klick, ohne JavaScript weder Pille noch Abstand, aber der Hinweis.
- Workflow „Testseiten": `python widgets/stationen/pruefen.py --ohne-browser` ergänzen.

**Schritt 7 – Beschreibungen nachziehen.**

- SPEC.md: 6.4 und 6.5 kurz fassen und auf dieses Dokument verweisen, 7 (Einklappen per Checkbox gilt nur noch
  für die Karte), 8 (Ungeprüftes), Version.
- README.md: „Was die erzeugte Seite kann" (Stationen und Einklappen mit JavaScript, Ohne JavaScript).
- ARCHITEKTUR.md: Stand, Tabelle 4, 8.10 („Mit den Stationen festgelegt": gemeinsame Zeitleiste, `<album-abschnitt>`,
  Hinweis ohne JavaScript), 9.
- DESIGN.md: Tabelle 8 (Stationen verweisen hierher; „Leichte Fläche" nicht betroffen).
- WANDERUNG.md: 10 und 15.3 (gemeinsame Zeitleiste, neue gemeinsame Dateien), 15.6 (`<album-abschnitt>`).
- AGENTS.md: Aufbau von `fotoalbum.py`, Liste der Components und Prüfskripte.
- Dieses Dokument: Stand, Abschnitt 12.

## 15. Prüfen

Zusätzlich zu den Prüfungen in AGENTS.md:

- Prüfskript `python widgets/stationen/pruefen.py` (Schritt 6), nach jeder Änderung an Stationen, Zeitleiste
  oder Abschnitt; nach Änderungen an der Zeitleiste auch `widgets/wanderung/pruefen.py`.
- Testseite: `python widgets/stationen/testseite.py <ordner>` oder auf GitHub Pages unter
  `<branch>/stationen/`. Testfälle:

  | Fall | prüft |
  |---|---|
  | `beispiel` | die Stationen aus README.md |
  | `symbole` | jedes Symbol der Tabelle einmal, dazu `punkt` |
  | `nur-name-nur-text` | Einträge nur mit Name, nur mit Text, gemischt |
  | `lang` | langer Text, sehr lange Wörter (Umbruch), viele Einträge |
  | `einer` | eine einzige Station: keine Linie |
  | `unbekannt` | JSON mit unbekanntem Symbol (fremde Seite): Punkt |
  | `im-abschnitt` | in `<album-abschnitt>`: Startzustand, Klick, Attribut `offen` |

- Aussehen gleich wie Version 1.7 (Bildvergleich, Schritt 5); Desktop und Handy, hell und dunkel.
- Ohne JavaScript: weder Pille noch Zeitleiste noch zusätzlicher Abstand, dafür der Hinweis.
- Beispielalbum: Stationen und Karte einklappen, Startzustand Desktop (offen) und Handy (zu).
- Wanderung „Unterwegs" unverändert (Bildvergleich, Schritt 2).
