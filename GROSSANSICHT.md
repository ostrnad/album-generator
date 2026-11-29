# GROSSANSICHT – Die Großansicht als Web Component

**Stand: umgesetzt, noch nicht angeschlossen.** Vorhaben A aus [GRUNDANSICHT.md](GRUNDANSICHT.md): die
Großansicht als Web Component `<album-grossansicht>` in `widgets/grossansicht/`, dazu der gemeinsame Teil
`widgets/gemeinsam/knoepfe.js`. Angeschlossen ans Album wird sie erst in Vorhaben C; bis dahin läuft sie nur auf
ihrer Testseite. Der Implementierungsplan (Abschnitt 14) ist abgearbeitet; was geprüft ist, steht in Abschnitt 12,
offene Punkte in Abschnitt 13.

Dieses Dokument beschreibt, was die Component tut und wie sie aussieht. Es baut auf dem Grunddesign in
[DESIGN.md](DESIGN.md) auf, auf den Grundsätzen in [SPEC.md](SPEC.md) (6.2 und 6.3), auf der Architektur in
[ARCHITEKTUR.md](ARCHITEKTUR.md) und auf der gemeinsamen Grundlage von Raster, Großansicht und Galerie in
[GRUNDANSICHT.md](GRUNDANSICHT.md). Vorbilder sind [STATIONEN.md](STATIONEN.md) und [KARTE.md](KARTE.md).

## 1. Zweck

Die Großansicht zeigt ein Foto bildschirmfüllend, mit Unterschrift und Datum, und lässt durch eine Reihe von
Fotos blättern und das große Bild speichern.

- Sie ist die einzige Großansicht der Seite. Andere Widgets (Raster, Wanderung) öffnen sie über das Ereignis
  `album-grossansicht` (GRUNDANSICHT 7.1) und bestimmen damit, welche Bilder in welcher Reihenfolge
  durchgeblättert werden (SPEC 9.6).
- Der Umbau ändert weder die `album.toml` (G6) noch Aussehen und Bedienung mit JavaScript (ARCHITEKTUR 2,
  GRUNDANSICHT 8). Die Großansicht ohne JavaScript (GRUNDANSICHT 5.2, 6) schreibt der Bau; die Component
  umschließt sie und ersetzt sie, sobald sie läuft.
- Panoramen sind nicht Teil der Großansicht (SPEC 6.7); das Raster schickt sie nicht mit.

## 2. Begriffe

| Begriff | Bedeutung |
|---|---|
| Liste | die Bilder aus `detail.bilder` des letzten Ereignisses, in ihrer Reihenfolge |
| aktuelles Bild | das Bild der Liste, das gerade gezeigt wird; Zähler „i / n" |
| Vorschau | kleinere Fassung (im Album die 1280er), sofort gezeigt, bis das große Bild da ist |
| großes Bild | das Bild bis 4000 px (`vollbild`); gezeigt und gespeichert |
| Bühne | die Fläche zwischen Kopfleiste und Unterschrift, in die das Bild eingepasst wird |
| Auslöser | das Element, das das Ereignis ausgelöst hat; bekommt beim Schließen den Fokus zurück |

## 3. Konfiguration

Keine neuen Schlüssel, nichts ändert sich (G6). Wie bisher wirken:

- `vorschau_gross`, `vollbild`, `qualitaet_vollbild`: Größen der Bilder, die die Großansicht zeigt.
- `bilddatum_anzeigen`: Ohne Datum schickt das Raster kein `datum` (GRUNDANSICHT 5.1); die Großansicht zeigt dann
  keins.

## 4. Eingabe

Die Component hat keine Eigenschaft `daten` und keinen Ausschnitt im JSON-Block: Was sie zeigt, kommt mit dem
Ereignis (GRUNDANSICHT 7.1); die Bilder findet sie per `id` auf der Seite (ARCHITEKTUR 3.4).

### 4.1 Ereignis `album-grossansicht`

Die Component hört am `document` darauf. Das Ereignis kommt mit `bubbles` und `composed` auch aus dem Shadow
DOM anderer Widgets.

```js
detail = {
  bilder: [{bild: "voll-3", vorschau: "vorschau-3", unterschrift: "…", datum: "2026-07-12",
            name: "IMG_1234.jpg", breite: 4000, hoehe: 3000}, …],
  start: 0
}
```

Felder und Bedeutung wie GRUNDANSICHT 7.1. Ergänzend:

- `bilder` leer oder kein Feld: Das Ereignis wird nicht beachtet.
- `start` außerhalb der Liste oder keine Zahl: Es wird auf die Liste begrenzt (0 bzw. letztes Bild).
- Ein Eintrag, dessen `bild` sich nicht auflösen lässt, wird trotzdem gezeigt: mit der Vorschau, wenn es sie
  gibt, sonst mit leerem Passepartout. „Speichern" tut dann nichts.
- Kommt das Ereignis, während die Großansicht offen ist, ersetzt es Liste und aktuelles Bild; es entsteht kein
  weiterer Eintrag im Verlauf (Entscheidung 4).
- Die Texte werden als Text gesetzt (`textContent`), nie als HTML.

### 4.2 Bilder per `id`

| `id` aus dem Ereignis | dahinter (GRUNDANSICHT 4) | was die Component damit macht |
|---|---|---|
| `bild`, Foto der Galerie | `<img id="voll-k">` in der Großansicht ohne JavaScript, Data-URL | nimmt dessen `src` direkt, keine Blob-URL |
| `bild`, Foto außerhalb der Galerie | `<script id="voll-k">`, Base64 | Blob-URL über `AlbumEinbettung.bildUrl`, höchstens 4 gleichzeitig (7.4) |
| `vorschau`, Foto der Galerie | `<img id="vorschau-k" srcset>` im Raster | die größte Quelle aus `srcset` (die 1280er), nicht `currentSrc` (Entscheidung 5) |
| `vorschau`, Foto außerhalb der Galerie | `<script id="vorschau-k">` mit der 1280er | `AlbumEinbettung.bildUrl`; wird von der Großansicht nie freigegeben |

### 4.3 Inhalt des Elements

Im Album steht die Großansicht ohne JavaScript im Element (GRUNDANSICHT 5.2):

```html
<album-grossansicht thema>
  <div class="gross" id="gross-1">…<img id="voll-1" loading="lazy" …>…</div>
  …
</album-grossansicht>
```

- Sobald die Component läuft, hängt sie ihr Shadow DOM ohne `<slot>` an: Der Inhalt ist dann nicht mehr zu
  sehen und nimmt keinen Platz ein, bleibt aber im Dokument, damit `voll-k` per `id` zu finden ist. Die
  unsichtbaren `<img loading="lazy">` lädt der Browser nicht.
- Die Component liest aus dem Inhalt nichts außer den Bildern per `id`. Unterschrift, Datum und Name kommen
  immer aus dem Ereignis.
- Auf einer fremden Seite darf das Element leer sein.

## 5. Platz auf der Seite

- Geschlossen: nichts zu sehen, kein Platz (`:host` mit `display:none`).
- Offen: über der ganzen Seite (`position:fixed`, `inset:0`, `z-index:10`, wie `.lb` heute). Die Seite darunter
  scrollt nicht (`overflow:hidden` am `<html>`, wie heute).
- Im Album steht das Element an der Stelle der heutigen `.lb`, nach dem Seiteninhalt (GRUNDANSICHT 5.2).

## 6. Aufbau und Aussehen

Maße und Farben wie in Version 1.9 (CSS `.lb*`, `.rund`, `.speichern`, `.nav` in `fotoalbum.py`); sie werden
unverändert ins Shadow DOM übernommen.

```
┌──────────────────────────────────────────────────────────────┐
│ 3 / 12                              (☾)  [⤓ Speichern]  (✕) │  Kopfleiste
│                                                              │
│  (‹)        ┌───────────────────────────┐              (›)  │
│             │  Passepartout, Rand 28 px │                    │  Bühne
│             │        [ Foto ]           │                    │
│             └───────────────────────────┘                    │
│                     Unterschrift                             │  Text
│                     12. Juli 2026                            │
└──────────────────────────────────────────────────────────────┘
```

| | Desktop | Handy (bis 700 px) |
|---|---|---|
| Grund | „Grund Großansicht" `--lb-bg` | gleich |
| Raster | Spalten 48 px · Rest · 48 px; Zeilen Kopf · Bühne · Text | 2 Spalten; Zeilen Kopf · Bühne · Text · Blättern |
| Abstand | 12 px senkrecht, 24 px waagrecht; Rand 20 px oben, 28 px seitlich und unten | 14 px; Rand 16 px |
| Passepartout | `--mat`, Rand 28 px, Schatten `--mat-shadow` plus `0 16px 48px rgba(0,0,0,.14)` | Rand 14 px |
| Zähler | 15 px, „Gedämpft Großansicht" `--lb-muted` | gleich |
| Hell/Dunkel, Schließen | runder Knopf 44 px, Rand `--lb-muted`, Symbol 18 px | gleich |
| Speichern | betonter Knopf 44 px hoch, Symbol 18 px und „Speichern" 15 px | gleich |
| Blättern | schwebender Knopf 48 px, Symbol 20 px, links und rechts mittig neben der Bühne; am Rand der Liste 35 % deckend und ohne Wirkung | unten links und rechts unter dem Text |
| Unterschrift | 18 px, ausgeglichener Umbruch, lange Wörter brechen | 17 px |
| Datum | 14 px, `--lb-muted`, unter der Unterschrift | gleich |
| Textbereich | mindestens 46 px hoch, mittig | gleich |
| Platzhalter | Fläche `rgba(127,127,127,.18)` hinter dem Bild, solange es lädt | gleich |
| Fokusrahmen | 2 px in `--fg`, 3 px Abstand (wie `:focus-visible` des Rumpfs) | gleich |

- Abstände zwischen den Knöpfen der Kopfleiste 8 px; Zähler links, Knöpfe rechts.
- Ohne Unterschrift bleibt die Zeile leer, ohne Datum ebenso; der Textbereich behält seine Mindesthöhe, damit das
  Bild beim Blättern nicht springt.
- Ohne Attribut `thema` fehlt der Hell/Dunkel-Knopf (Entscheidung 2).
- Symbole wie heute: Mond und Sonne, Pfeil nach unten auf Linie, Kreuz, Winkel links und rechts.

## 7. Bedienung

Wie SPEC 6.3, Ablauf wie im heutigen Skript (Abschnitt „Großansicht" in `JS`).

### 7.1 Öffnen

- Auf das Ereignis (4.1): Liste übernehmen, Bild `start` zeigen, Seite festhalten (5), Fokus auf „Schließen",
  einen Eintrag im Verlauf anlegen (`history.pushState`).
- Auslöser ist das erste Element des Ereignispfads (`composedPath()[0]`), sonst `event.target`.
- Attribut `offen` am Element, solange die Großansicht offen ist.

### 7.2 Blättern

- Knöpfe ‹ und ›, Pfeiltasten links und rechts, Wischen nach links und rechts.
- Wischen: ein Finger auf der Bühne, waagrecht mehr als 50 px und mehr als 1,5-mal so weit wie senkrecht; nicht,
  solange die Seite per Pinch gezoomt ist (`visualViewport.scale > 1,01`). Die Bühne erlaubt dem Browser nur
  senkrechtes Verschieben und Pinch-Zoom (`touch-action: pan-y pinch-zoom`).
- Am Anfang und Ende der Liste geht es nicht weiter (kein Umlauf); der Knopf ist dann abgeschaltet.
- Blättern legt keinen Eintrag im Verlauf an.

### 7.3 Schließen

- Knopf ✕, Esc, Klick auf die freie Bühne neben dem Bild, Zurück-Taste des Browsers.
- Beim Schließen: Seite wieder scrollbar, Bild entfernt, Fokus zurück zum Auslöser (falls er noch im Dokument
  ist), Attribut `offen` weg. Wurde nicht über die Zurück-Taste geschlossen, nimmt die Component ihren
  Verlaufseintrag mit `history.back()` zurück.
- Wer das Attribut `offen` von außen entfernt, schließt die Großansicht. Setzen von außen öffnet nichts (es
  fehlt die Liste).

### 7.4 Bilder laden

- Beim Zeigen eines Bildes steht sofort die Vorschau im Passepartout (gibt es keine, bleibt der Platzhalter).
- Nach 30 ms (wie heute, damit schnelles Blättern nicht jedes große Bild dekodiert) wird das große Bild geladen
  und, sobald es fertig ist, gegen die Vorschau getauscht, falls das Bild noch aktuell ist.
- **Höchstens 4 Blob-URLs gleichzeitig** (SPEC 6.3): Nur Bilder aus `<script>`-Blöcken brauchen eine. Die
  Component merkt sich, für welche `bild`-`id`s sie eine angefordert hat, und gibt beim fünften die älteste über
  `AlbumEinbettung.freigeben` wieder frei, nie die des aktuellen Bildes. Vorschauen gibt sie nicht frei, weil
  andere Widgets sie zeigen (Wanderung).
- Bilder der Galerie stehen als Data-URL im `<img>` der Grundansicht und brauchen keine Blob-URL.

### 7.5 Einpassen

- Das Bild wird per JavaScript in die Bühne eingepasst, abzüglich des Passepartout-Rands, nie über seine eigene
  Größe hinaus (Maßstab höchstens 1); bei jeder Änderung der Fenstergröße neu.
- Grundlage sind `breite` und `hoehe` aus dem Ereignis, damit Vorschau und großes Bild gleich groß stehen und
  nichts springt. Fehlen sie (fremde Seite), gilt die Größe des Bildes, sobald es geladen ist: erst die der
  Vorschau, dann die des großen Bildes.

### 7.6 Speichern

- „Speichern" lädt das große Bild als `name` herunter, ohne `name` als `foto.jpg` (`<a download>`).
- Hat das große Bild eine Blob-URL (7.4), wird sie benutzt.
- Steht es als Data-URL im `<img>`, macht die Component daraus kurz eine eigene Blob-URL und gibt sie nach
  einer Minute wieder frei (Entscheidung 7). Sie zählt nicht zu den 4 aus 7.4, weil sie nur so lange lebt, bis
  der Browser den Download übernommen hat.

### 7.7 Hell/Dunkel

- Der Knopf löst `album-thema` am Element aus (`bubbles`, `composed`, kein `detail`; GRUNDANSICHT 7.2). Der
  Rumpf schaltet um; die Component selbst ändert nichts am Thema und schreibt nichts in `localStorage`.
- Das Symbol zeigt wie beim Knopf des Rumpfs, wohin umgeschaltet wird: Mond im Hellen, Sonne im Dunkeln. Die
  Component liest dazu `data-theme` am `<html>` (`dark`/`light`), sonst `prefers-color-scheme`, und beobachtet
  beides (Entscheidung 3).
- Nur mit Attribut `thema` (Entscheidung 2).

### 7.8 Fokus

Wie heute (SPEC 6.3), ohne weiteren Ausbau (G5): Beim Öffnen auf „Schließen", Tab und Umschalt+Tab bleiben in
der Großansicht, beim Schließen zurück zum Auslöser. Rolle `dialog`, `aria-modal`, Beschriftungen der Knöpfe wie
heute.

## 8. Gemeinsame Teile

### 8.1 Schon vorhanden und mitbenutzt

| Datei | wofür |
|---|---|
| `einbettung.js` | `AlbumEinbettung.bildUrl` für Bild und Vorschau, `freigeben` für die Grenze von 4 Blob-URLs |
| `format.js` | `AlbumFormat.datum` für das Datum (`12. Juli 2026`); Gegenstück in Python ist `datum_text`, das die Großansicht ohne JavaScript beschriftet. Beide prüft schon `widgets/karte/pruefen.py` gegeneinander |
| `zeichnen.js` | `AlbumZeichnen.svg` für die Symbole |

### 8.2 Neu: `widgets/gemeinsam/knoepfe.js` – `window.AlbumKnoepfe` (Entscheidung 8)

Großansicht, Wanderung und Panorama bauen dieselben Knöpfe aus DESIGN 5 und dieselben Bedienungssymbole je
selbst nach (`wanderung.js`: `I_ZURUECK`, `I_WEITER`, `I_X`, `.rund`; `panorama.js`: `.zoom button`; in
`fotoalbum.py` `I_PREV`, `I_NEXT`, `I_X`, `I_SAVE`, `I_MOON`, `I_SUN`). Deshalb gibt es sie jetzt gemeinsam:

- `AlbumKnoepfe.CSS`: die Knopfarten aus DESIGN 5 für ein Shadow DOM:

  | Klasse | DESIGN 5 | Maße |
  |---|---|---|
  | `.k-rund` | runder Knopf | 44 × 44 px, durchsichtig, 1 px Rand `--k-rand` (Standard `--muted`) |
  | `.k-betont` | betonter Knopf | 44 px hoch, `--btn-bg`/`--btn-fg`, Symbol und Wort, 15 px |
  | `.k-schwebend` | schwebender Knopf | `--k-groesse` (Standard 44 px), `--nav-bg`/`--nav-shadow` |

  dazu `[disabled]` (35 % deckend), Fokusrahmen und die Grundregeln für `button` (Schrift erben,
  `-webkit-tap-highlight-color`).
- `AlbumKnoepfe.symbol(name, groesse, klasse)`: SVG der Bedienungssymbole `zurueck`, `weiter`, `zu`,
  `speichern`, `mond`, `sonne` (über `AlbumZeichnen.svg`, ohne `groesse` 20 px beim Blättern, sonst 18 px;
  `klasse` setzt eine Klasse am `<svg>`). `zeichnen.js` muss erst beim Aufruf geladen sein, nicht schon beim
  Laden von `knoepfe.js` (`komponenten_js` sortiert die gemeinsamen Dateien alphabetisch). Getrennt von `symbole.js`, die nur die Symbole der Stationen und
  Halte enthält und von `fotoalbum.py` als JSON gelesen wird.
- In A benutzt sie nur die Großansicht. Wanderung und Panorama werden später umgestellt (in C oder als eigene
  Aufgabe), jeweils mit Bildvergleich vorher/nachher; A ändert ihre Dateien nicht (GRUNDANSICHT 9).

### 8.3 Bewusst nicht gemeinsam

- **Einpassen, Blättern, Wischen, Verlauf:** braucht nur die Großansicht. Die Wanderung hat ein kleines Fenster
  mit Blättern, aber ohne Einpassen und Verlauf; sie öffnet für die große Ansicht diese Component.
- **Thema erkennen** (7.7): heute nur hier; der Rumpf hat seine eigene Logik in `JS` und bleibt dabei.
- **Grenze der Blob-URLs:** gehört zur Großansicht, nicht zu `einbettung.js`; andere Widgets halten ihre Bilder
  dauerhaft (Karte, Panorama) oder geben sie selbst frei.

## 9. Schnittstellen

### 9.1 `<album-grossansicht>`

| | |
|---|---|
| Datei | `widgets/grossansicht/grossansicht.js`, braucht aus `widgets/gemeinsam/` `einbettung.js`, `zeichnen.js`, `format.js`, `knoepfe.js` |
| Element | `<album-grossansicht>`, höchstens eines je Seite |
| Eingabe | Ereignis `album-grossansicht` am `document` (4.1); keine Eigenschaft `daten` |
| Inhalt | die Großansicht ohne JavaScript (4.3); wird durch das Shadow DOM ersetzt |
| Bilddaten | `bild` und `vorschau` sind `id`s von `<img>`- oder `<script>`-Elementen der Seite (4.2) |
| Attribute | `thema`: Hell/Dunkel-Knopf zeigen (Entscheidung 2) |
| Farben | `--lb-bg`, `--lb-muted`, `--fg`, `--mat`, `--mat-shadow`, `--btn-bg`, `--btn-fg`, `--nav-bg`, `--nav-shadow` |
| Schrift | `--album-schrift`, Standard: die Schrift der Umgebung |
| Ereignisse | löst `album-thema` aus (7.7) |
| Zustand | Attribut `aktiv`, sobald die Component läuft; `offen`, solange sie offen ist (entfernen schließt) |
| Seite | setzt beim Öffnen `overflow:hidden` am `<html>`, legt einen Eintrag im Verlauf an und hört auf `popstate`, `keydown` und `resize` (nur solange offen wirksam) |

### 9.2 Im Album (Vorhaben C)

```html
<album-grossansicht thema>…Großansicht ohne JavaScript (GRUNDANSICHT 5.2)…</album-grossansicht>
```

- `KOMPONENTEN_BRAUCHEN["grossansicht"] = ["format", "knoepfe", "zeichnen"]`; bis dahin ergänzt die Testseite den
  Eintrag nur zur Laufzeit.
- Der Rumpf hört auf `album-thema` und schaltet um wie mit seinem eigenen Knopf.
- Das alte `.lb`-HTML, die `.lb*`-Regeln, `.speichern`, `.nav` und der Abschnitt „Großansicht" in `JS` entfallen.
  `.rund` bleibt für den Knopf des Rumpfs.
- Die Großansicht steht in jedem Album mit mindestens einem Foto (Galerie oder Wanderung).
- Das vorläufige CSS der Großansicht ohne JavaScript (`OHNE_JS_CSS`) und der Ersatz für das Raster
  (`ERSATZ_JS`) in `widgets/grossansicht/testseite.py` werden durch das CSS des Rumpfs (B) bzw. `<album-raster>`
  ersetzt.
- Der Bildvergleich im Prüfskript vergleicht dann das Album mit der Component gegen die Testseite statt die alte
  Großansicht gegen die neue; er bleibt so sinnvoll.

### 9.3 Auf einer fremden Seite

`einbettung.js`, `zeichnen.js`, `format.js`, `knoepfe.js` sowie `grossansicht.js` einbinden, ein leeres
`<album-grossansicht>` auf die Seite stellen, die Bilder als `<img>` oder `<script type="application/octet-stream"
data-typ="image/jpeg">` mit `id` dazu, Farben über die Variablen setzen. Ein Widget wie die Wanderung öffnet sie
dann per Ereignis. Den Hell/Dunkel-Knopf nur mit `thema`, wenn die Seite auf `album-thema` hört.

## 10. Allgemeines

### 10.1 Ohne JavaScript

Die Großansicht ohne JavaScript (GRUNDANSICHT 6) schreibt der Bau, ihr CSS steht im Rumpf (Vorhaben B). Die
Component läuft dann nicht; ihr Element ist unbekannt und zeigt seinen Inhalt. Für die Testseite gilt 14,
Schritt 3.

### 10.2 Hell und Dunkel

Nur Farben aus DESIGN 2 über CSS-Variablen; die dunklen Werte kommen von außen (`DARK_VARS`). Neue Farben gibt
es nicht. Die Schattenfarbe `rgba(0,0,0,.14)` des Passepartouts ist wie heute fest.

### 10.3 Abgrenzung

- Kein Zoomen im Bild außer dem Pinch-Zoom des Browsers, kein Umlauf am Ende, keine Diashow.
- Kein Öffnen per Adresse `#gross-k` mit JavaScript (GRUNDANSICHT 6).
- Keine Panoramen (1).
- Keine neuen Schlüssel.

### 10.4 Grundsätze

- **G1:** Code und Symbole stecken in der Datei; Bilder kommen nur von der Seite.
- **G2′:** Ohne JavaScript die einfache Großansicht des Baus (10.1).
- **G3:** Keine Metadaten: Die Component zeigt nur, was im Ereignis steht; die Bilder sind beim Bau ohne EXIF
  erzeugt.
- **G5:** Tastatur und Fokus wie heute, ohne Ausbau (7.8).
- **G6:** Konfiguration unverändert.

## 11. Entscheidungen

Festlegungen nach dem Vorbild der vorhandenen Widgets (ARCHITEKTUR 8.10). 1 folgt aus ARCHITEKTUR 2 und
GRUNDANSICHT; 2–10 waren Vorschläge, die der Nutzer vor der Umsetzung bestätigt hat („Passt so"), jeweils ohne die
genannte Alternative.

1. **Aussehen und Bedienung wie Version 1.9** (6, 7), geprüft per Bildvergleich (14, Schritt 6).
2. **Hell/Dunkel-Knopf nur mit Attribut `thema`.** Im Album setzt der Bau es (C). Auf einer fremden Seite, die
   nicht auf `album-thema` hört, gäbe es sonst einen Knopf ohne Wirkung. Alternative: Knopf immer da, Attribut
   `ohne-thema` blendet ihn aus.
3. **Symbol des Hell/Dunkel-Knopfs** aus `data-theme` am `<html>`, sonst `prefers-color-scheme`, beobachtet per
   `MutationObserver` und `matchMedia` (7.7). Der Rumpf braucht dafür nichts Neues. Alternative: eine
   CSS-Variable aus `DARK_VARS`, die die Component ausliest; das hieße eine Änderung am Rumpf in C.
4. **Ereignis bei offener Großansicht** ersetzt Liste und Bild ohne weiteren Verlaufseintrag (4.1).
5. **Vorschau aus `srcset` die größte Quelle** (4.2), wie heute die 1280er. `currentSrc` wäre am Handy oft die
   480er und sähe bis zum großen Bild unscharf aus.
6. **Blob-URLs nur für Bilder aus `<script>`-Blöcken**, höchstens 4, freigegeben über `AlbumEinbettung.freigeben`;
   Vorschauen nie (7.4). Bilder der Galerie gehen als Data-URL direkt ins `<img>`.
7. **Speichern aus der Data-URL** über eine kurzlebige eigene Blob-URL (7.6), weil manche Browser große
   Data-URLs nicht als Download annehmen. Alternative: Data-URL direkt in `<a download>` (einfacher, ungeprüft
   für große Bilder).
8. **Neue gemeinsame Datei `knoepfe.js`** mit Knopfarten und Bedienungssymbolen (8.2), in A nur von der
   Großansicht benutzt; Umstellung von Wanderung und Panorama später. Das ist eine neue Datei in
   `widgets/gemeinsam/`, also außerhalb von `widgets/grossansicht/` (GRUNDANSICHT 9); B ändert dort nichts, ein
   Konflikt ist nicht zu erwarten. Alternative: alles in `grossansicht.js` lassen.
9. **Zustand** über die Attribute `aktiv` und `offen`; `offen` entfernen schließt (7.3, 9.1). Kein öffentlicher
   Aufruf wie `oeffnen()`: geöffnet wird nur per Ereignis (ARCHITEKTUR 3.3).
10. **Testseite ohne Änderung an `fotoalbum.py`** (GRUNDANSICHT 9): Sie schreibt die Grundansicht nach
    GRUNDANSICHT 5 selbst, mit Bildern aus `fotoalbum.bild_verarbeiten` (dieselben Bytes wie im Album), ergänzt
    `KOMPONENTEN_BRAUCHEN` nur zur Laufzeit, löst das Ereignis mit einem kleinen Ersatz für das Raster aus und
    bringt vorläufig eigenes CSS für die Großansicht ohne JavaScript mit, bis B es in den Rumpf bringt (14,
    Schritt 3). Zum Vergleich legt sie ein mit `fotoalbum.py build` gebautes Album mit denselben Fotos dazu
    (heutige Großansicht).

## 12. Ungeprüft

- Geprüft in Chrome (Playwright), Desktop- und Handybreite, hell und dunkel, ohne JavaScript:
  - Aussehen pixelgleich mit der Großansicht von Version 1.9: alle sieben Fotos des Falls `raster` (quer, hoch,
    quadratisch, klein; mit und ohne Unterschrift und Datum; erstes und letztes), Album aus `fotoalbum.py build`
    gegen die Testseite, nach dem Laden des großen Bildes. Das Prüfskript wiederholt das für drei Fotos.
  - Alles, was das Prüfskript im Browser prüft (15), besteht; dass die Prüfungen anschlagen, ist mit absichtlich
    eingebauten Fehlern ausprobiert (Grenze der Blob-URLs, Rand des Passepartouts, Esc).
  - Wischen nur mit künstlichen Touch-Ereignissen, nicht mit echten Fingern.
- Nicht geprüft: Safari, Firefox, echte Handys; Speichern am iPhone (SPEC 8); Speicherbedarf mit vielen großen
  Bildern; das Bild vor dem Laden des großen Bildes (Vorschau) nur auf gleiche Größe, nicht pixelweise.

## 13. Offene Punkte

- Wie das Raster den Auslöser setzt (Fokus beim Schließen, 7.1), legt B fest; die Component nimmt
  `composedPath()[0]`.
- Ob die unsichtbaren `<img loading="lazy">` der Großansicht ohne JavaScript mit JavaScript wirklich nie geladen
  werden, wird mit 36 Bildern geprüft (GRUNDANSICHT 11, Speicherbedarf).
- Ob das Element vor dem Laden des Skripts kurz seinen Inhalt zeigt, hängt vom CSS des Rumpfs ab (B: Regeln nur
  mit `html:not(.js)` und `:target`); auf der Testseite geprüft.
- **Für B:** Das `<img>` im Raster wiederholt heute die 480er Vorschau als `src`, obwohl sie schon in `srcset`
  steht (Version 1.9, `cmd_build`); die Testseite macht es ebenso. Damit steht die 480er zweimal in der Datei,
  entgegen „jedes Bild genau einmal" (GRUNDANSICHT 12). Das Prüfskript zählt deshalb je `<img>` jede Fassung
  einmal.
- Anschluss, Verweise in AGENTS.md, ARCHITEKTUR.md, SPEC.md, README.md und DESIGN.md sowie das erweiterte
  `detail` der Wanderung: Vorhaben C.

## 14. Implementierungsplan

Alle Schritte sind umgesetzt (Branch `feat/grossansicht`, je Schritt ein Commit; Schritt 6 hat keinen eigenen,
der Bildvergleich steckt im Prüfskript). `fotoalbum.py` ist unverändert (GRUNDANSICHT 9). Was dabei geprüft
wurde, steht in 12.

**Schritt 1 – Beschreibung.** Dieses Dokument.

**Schritt 2 – `widgets/gemeinsam/knoepfe.js`:** Knopfarten und Bedienungssymbole (8.2).

**Schritt 3 – Testseite ohne Component.** `widgets/grossansicht/testseite.py` nach dem Muster der anderen
(`widgets/gemeinsam/testseite.py`):

- Testfotos aus `erzeugen.foto()` (`widgets/wanderung/testdaten/erzeugen.py`), verarbeitet mit
  `fotoalbum.bild_verarbeiten`; Unterschriften und Daten im Python der Testseite (synthetisch).
- Grundansicht nach GRUNDANSICHT 5: Raster mit `foto-k`, `vorschau-k` und Link auf `#gross-k`, darunter
  `<album-grossansicht thema>` mit den `gross-k`. Bilder außerhalb der Galerie als `<script>`-Blöcke.
- Ersatz für das Raster: ein paar Zeilen Skript, die einen Klick auf ein Foto abfangen und `album-grossansicht`
  aus den Attributen des `<figure>` auslösen (GRUNDANSICHT 5.1, 7.1); dazu ein Hörer für `album-thema`, der
  umschaltet.
- Vorläufiges CSS der Großansicht ohne JavaScript (GRUNDANSICHT 6), gekennzeichnet; es entfällt, sobald B es in
  `fotoalbum.CSS` gebracht hat.
- Beispielalbum mit denselben Fotos, gebaut mit `fotoalbum.py build` (heutige Großansicht, zum Vergleich).
- Fälle (15) und die Ansicht ohne JavaScript im `<iframe sandbox>`.

**Schritt 4 – Component: Darstellung, Öffnen, Blättern, Schließen.** `widgets/grossansicht/grossansicht.js`:
Shadow DOM mit dem CSS aus 6, Ereignis (4.1), Bilder per `id` (4.2), Vorschau und großes Bild (7.4), Einpassen
(7.5), Knöpfe zum Blättern und Schließen, Klick neben das Bild, Attribute `aktiv` und `offen`.

**Schritt 5 – Component: übrige Bedienung.** Tasten und Tab (7.2, 7.3, 7.8), Wischen, Verlauf und Zurück-Taste,
Speichern (7.6), Hell/Dunkel-Knopf (7.7), Grenze der Blob-URLs (7.4).

**Schritt 6 – Bildvergleich mit Version 1.9.** Playwright, pixelweise (Pillow `ImageChops.difference`): je ein
Hoch-, Quer- und Quadratbild, mit und ohne Unterschrift und Datum, erstes und letztes Bild; Desktop und Handy,
hell und dunkel; Album (heute) gegen Testseite (Component). Abweichungen beheben oder begründen. Ergebnis in 12.

**Schritt 7 – Prüfskript.** `widgets/grossansicht/pruefen.py` nach dem Muster der anderen (15), im Workflow
`.github/workflows/testseiten.yml` mit `--ohne-browser`.

**Schritt 8 – Beschreibung nachziehen.** Stand, 12, 13 dieses Dokuments; Hinweise für C in 9.2.

## 15. Prüfen

Zusätzlich zu den Prüfungen in AGENTS.md:

- Prüfskript `python widgets/grossansicht/pruefen.py`, Exit-Code 1 bei Fehlern:
  - Python (immer): Die Testseite baut; jede Fallseite hat die Grundansicht nach GRUNDANSICHT 5 (je Foto der
    Galerie `foto-k`, `vorschau-k`, `gross-k`, `voll-k`, Links zurück und weiter, beim ersten kein „zurück",
    beim letzten kein „weiter", Schließen-Link auf `#foto-k`); jedes Bild genau einmal in der Seite; die
    Großansicht ohne JavaScript enthält ein fertig formatiertes Datum genau dann, wenn das Ereignis eins
    schickt.
  - Browser (wenn Node mit Playwright da ist): Öffnen per Klick, Zähler, Unterschrift, Datum (`format.js`),
    Blättern per Knopf, Taste und Wischen, Grenzen am Anfang und Ende, Schließen per Knopf, Esc, Klick neben das
    Bild und Zurück-Taste, Verlauf danach so lang wie vorher, Fokus zurück, Speichern (Dateiname, Inhalt gleich
    dem großen Bild), höchstens 4 Blob-URLs nach Blättern durch viele `<script>`-Bilder, Einpassen (nie größer
    als das Bild, passt in die Bühne, Handy und Desktop), `album-thema` beim Klick und Symbol nach
    `data-theme`, ohne `thema` kein Knopf; mit JavaScript bleibt `#gross-k` in der Adresse wirkungslos; ohne
    JavaScript öffnen, blättern, schließen per Link.
- Testseite: `python widgets/grossansicht/testseite.py <ordner>` oder auf GitHub Pages unter
  `<branch>/grossansicht/`. Testfälle:

  | Fall | prüft |
  |---|---|
  | `raster` | sechs Fotos (hoch, quer, quadratisch) und ein kleines (360 × 240, nicht vergrößert), mit und ohne Unterschrift und Datum, aus dem Raster geöffnet; Vorlage des Bildvergleichs |
  | `lang` | lange Unterschrift, sehr lange Wörter, viele Fotos |
  | `einzeln` | ein einziges Foto: beide Blätterknöpfe aus, Zähler „1 / 1" |
  | `skript` | Bilder nur in `<script>`-Blöcken (wie Fotos der Wanderung), mehr als 4: Grenze der Blob-URLs |
  | `minimal` | Ereignis nur mit `bild` (fremde Seite): Einpassen ohne Maße, `foto.jpg`, ohne `thema` kein Knopf |

- Aussehen gleich wie Version 1.9 (Bildvergleich im Prüfskript gegen `beispielalbum.html`, 14 Schritt 6); Desktop
  und Handy, hell und dunkel.
- Nach Änderungen an `format.js`, `zeichnen.js` oder `einbettung.js` auch die Prüfskripte der anderen Widgets.
