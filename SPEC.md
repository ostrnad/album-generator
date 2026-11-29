# SPEC – fotoalbum.py

Verbindliche Beschreibung dessen, was das Tool tut und tun soll. Abschnitte 1–7 beschreiben den umgesetzten
Stand (Version `1.13`), Abschnitt 8 die bekannten Lücken, Abschnitt 9 das Geplante mit offenen Entscheidungen.

## 1. Ziel und Grundsätze

- Familien-Fotoalbum als **standalone HTML-Datei**, optimiert auf 30–40 Bilder.
- Minimalistisch-ästhetisch, funktioniert auf Desktop und Handy.
- **G1 – Eine Datei:** Die HTML-Datei lädt nichts nach. Bilder, Schrift, CSS, JavaScript und Karte sind
  eingebettet. (Geplante Ausnahme: der verlinkte Modus, siehe 9.1.)
- **G2 – Grundansicht ohne JavaScript:** Titel, Raster, Unterschriften und Hell/Dunkel nach
  Systemeinstellung sind reines HTML/CSS. Großansicht, Speichern, Umschalter und Panorama-Widget sind Zusatz.
  *Entfällt mit der Umstellung auf Web Components* (Entscheidung des Nutzers); an ihre Stelle tritt G2′,
  siehe [ARCHITEKTUR.md](ARCHITEKTUR.md). Bis dahin gilt G2 für den umgesetzten Stand. Die Stationen sind
  seit Version 1.8, die Karte seit Version 1.9 eine Web Component; beide folgen schon G2′ (6.4, 6.6). Seit
  Version 1.10 gibt es ohne JavaScript auch eine einfache Großansicht (6.3); damit ist G2′ vollständig. Seit
  Version 1.11 ist auch die Großansicht mit JavaScript eine Web Component.
- **G3 – Keine Foto-Metadaten in der Ausgabe:** EXIF (inkl. GPS) wird nicht übernommen. Ausnahme sind die
  bewusst konfigurierten Wegpunkte.
- **G4 – Konfiguration von Hand editierbar:** TOML mit deutschen Schlüsseln und erklärenden Kommentaren.
- **G5 – Keine Anforderung an Screenreader und Tastaturbedienung:** Für die erzeugten Seiten spielen beide
  laut Nutzer keine Rolle. Vorhandene Tastaturbedienung darf bleiben, begründet aber keine Designentscheidung.
- **G6 – Die `album.toml` bleibt rückwärtskompatibel:** Änderungen am Format der Konfiguration werden immer
  so ausgeführt, dass jede bisher gültige `album.toml` unverändert weiter funktioniert und dasselbe Ergebnis
  liefert. Das heißt: neue Schlüssel sind optional und haben einen Default, der das bisherige Verhalten
  erhält; vorhandene Schlüssel werden weder umbenannt noch entfernt noch in ihrer Bedeutung geändert.
  Ist das im Einzelfall nicht möglich, wird **vor jeder Änderung am Code** ausdrücklich darauf hingewiesen
  und die Entscheidung des Nutzers abgewartet.
- Hauptverbreitungsweg ist die Weitergabe der Datei (Ablage in der Cloud); daneben eigener Server.

## 2. Kommandozeile

| Befehl | Wirkung |
|---|---|
| `init <ordner> [--force]` | schreibt `<ordner>/album.toml`; bricht ab, wenn sie existiert und `--force` fehlt |
| `build <album.toml oder ordner> [-o ausgabe]` | schreibt die HTML-Datei |

Fehler enden mit `Fehler: …` und Exit-Code ≠ 0. Meldungen sind deutsch.

## 3. `init`

- Erfasst Dateien mit Endung `.jpg .jpeg .heic .heif` (ohne versteckte Dateien), nicht rekursiv.
- Sortierung: nach EXIF-Aufnahmezeit, Bilder ohne Zeit ans Ende, jeweils nach Dateiname.
- `titel` = Ordnername. Datum: bei unterschiedlichen Aufnahmetagen `datum_von`/`datum_bis`, sonst `datum`;
  die jeweils andere Variante steht auskommentiert da.
- Pro Bild: `datei`, `unterschrift = ""`, `datum` (falls EXIF vorhanden).
- **Panorama-Erkennung:** Breite ≥ 2,2 × Höhe (`PANORAMA_AB`) → `panorama = true` plus Kommentar mit dem aus
  EXIF geschätzten Bildwinkel.
- **Wegpunkte aus GPS:** Aufeinanderfolgende Fotos (in Aufnahmereihenfolge) im Umkreis von 1 km
  (`WEGPUNKT_RADIUS_KM`) um das erste Foto der Gruppe werden ein Wegpunkt; Koordinate = Mittelwert, Datum =
  erstes Foto. Nicht aufeinanderfolgende Besuche desselben Orts bleiben getrennte Wegpunkte. Ohne GPS-Daten
  steht ein auskommentiertes Beispiel in der Datei.
- **Wanderungen aus GPX** (seit Version 1.12): `.gpx`-Dateien im Ordner werden zu Wanderungen zusammengefasst
  (eine Datei je Etappe), Fotos mit GPS bis 200 m neben der Route als `[[wanderung.foto]]` zugeordnet, dazu je
  Wanderung eine Schätzung der Kartenkacheln als Kommentar. Regeln: [WANDERUNG.md](WANDERUNG.md) 3.3 und 3.4.
  Eine GPX-Datei, die sich nicht lesen lässt, wird mit Hinweis übergangen. Ohne GPX-Dateien steht ein kurzer
  Kommentar da.

## 4. `build` – Validierung

- `titel` Pflicht. `datum` und `datum_von`/`datum_bis` schließen sich aus; ein Zeitraum braucht beide Enden.
- Stationen: `name` oder `text` Pflicht; `symbol` muss in der Symbol-Tabelle stehen (6.4).
- Wanderungen (seit Version 1.12, optional): `[[wanderung]]` mit `[[wanderung.etappe]]`, `[[wanderung.halt]]` und
  `[[wanderung.foto]]`; Schlüssel und Fehlerfälle in [WANDERUNG.md](WANDERUNG.md) 3.1 und 3.2. Eine einfache
  Tabelle `[wanderung]` statt `[[wanderung]]` ist ein Fehler. Verweist eine `[[wanderung.foto]]` auf eine `datei`,
  die mehrfach in `[[bild]]` steht, ist das ein Fehler wie bei `[galerie]`.
- Unbekannte Schlüssel in `[einstellungen]` und `[karte]` sind Fehler; Typen müssen zu den Defaults passen.
- Es muss gelten: `vorschau_klein < vorschau_gross <= vollbild`.
- Jede `datei` muss existieren (relativ zur `album.toml`). HEIC ohne `pillow-heif` ist ein Fehler.
- `panorama_bildwinkel`: 10–150 Grad. Wegpunkte: `lat`/`lon` Pflicht und im gültigen Bereich.
- `[galerie]` (seit Version 1.10, optional, 9.6): nur der Schlüssel `bilder`, eine nicht leere Liste; ein Eintrag
  ist ein Dateiname oder `{ bild = "…", unterschrift = "…" }` (beides Text, keine weiteren Schlüssel). Fehler:
  Verweis auf eine Datei, die es in `[[bild]]` nicht gibt; dasselbe Bild zweimal; dieselbe `datei` mehrfach in
  `[[bild]]`, wenn ein Verweis darauf zeigt. Ein `[[bild]]`, auf das nichts verweist, ergibt einen Hinweis und
  wird nicht verarbeitet. Einzelheiten und Meldungen: [RASTER.md](RASTER.md) 3.
- Datumsformat der Ausgabe: `12. Juli 2026`; Zeiträume verkürzt (`12. – 26. Juli 2026`,
  `28. Juli – 3. August 2026`).

## 5. `build` – Bildverarbeitung

- EXIF-Drehung wird angewendet, Modus RGB, ICC-Profil bleibt erhalten, sonstiges EXIF entfällt.
- Drei JPEG-Größen pro Foto (lange Kante): `vorschau_klein` 480, `vorschau_gross` 1280, `vollbild` 4000.
  Bilder werden nie vergrößert.
- Einbettung: beide Vorschauen als `srcset` mit data-URIs im `<img id="vorschau-k">` (ohne `src`, damit jede
  Vorschau nur einmal in der Datei steht); das große Bild als `<img id="voll-k" loading="lazy">` mit data-URI in der
  Großansicht ohne JavaScript (`gross-k`, nach dem Raster), damit das Raster zuerst erscheint; es wird erst beim
  Öffnen dekodiert. k ist die
  Bildnummer: die Fotos der Galerie ohne Panoramen, ab 1, danach die Fotos, die nur eine Wanderung zeigt, in
  Dateireihenfolge ([GRUNDANSICHT.md](GRUNDANSICHT.md) 4). Diese stehen nur als 1280er Vorschau und großes Bild in
  `<script>`-Blöcken `vorschau-k` und `voll-k` am Ende des `<body>`.
- Panorama: Breite ≤ `panorama_breite` (8192), als Base64 in `<script type="application/octet-stream"
  data-typ="image/jpeg" id="pano-N">` am Ende des `<body>` (ARCHITEKTUR.md 3.4). Dazu ein flacher Streifen
  mit höchstens 2560 px Breite (`PANO_VORSCHAU_BREITE`) als `<img>` mit data-URI im Raster.
- Verarbeitet und eingebettet werden nur Bilder, auf die etwas verweist (`[galerie]` oder eine Wanderung; ohne
  `[galerie]` alle), jedes einmal.
- Verarbeitung parallel in 4 Threads; Ausgabe wird stückweise geschrieben.

## 6. Die erzeugte Seite

### 6.1 Design „D · Passepartout"

- Das gemeinsame Grunddesign (Farben, Schrift, Abstände, Knöpfe und andere Bausteine) steht in
  [DESIGN.md](DESIGN.md). Die Abschnitte 6.1–6.7 beschreiben nur, was die einzelnen Teile darüber hinaus tun.
- Kopf zentriert: Titel, optionale Unterzeile (Zeilenumbrüche aus der Konfiguration bleiben erhalten),
  optionales Datum als Pille. Fuß: „N Fotos" (zählt die Galerie samt Panoramen).
- Das Raster zeigt die Galerie: mit `[galerie]` deren Einträge in ihrer Reihenfolge und mit ihrer Unterschrift,
  sonst alle `[[bild]]` in Dateireihenfolge (9.6).
- Das Raster ist seit Version 1.10 die Web Component `<album-raster>` um das HTML der Grundansicht
  ([RASTER.md](RASTER.md)); jedes Foto ist ein Link auf seine Großansicht ohne JavaScript.
- Raster: `repeat(auto-fill, minmax(min(300px, 44%), 1fr))` → 3 Spalten Desktop, 2 Spalten Handy; Inhalt max.
  1120 px breit. Umbruch auf Handy-Maße bei 700 px.
- Jedes Foto sitzt mittig in einem quadratischen Passepartout (9 % Rand) im eigenen Seitenverhältnis.

### 6.2 Hell/Dunkel

- Standard: `prefers-color-scheme`. Umschalter oben rechts und in der Großansicht.
- Die Wahl steht in `localStorage` unter dem festen Schlüssel `fotoalbum-theme` (`light`/`dark`) und gilt
  damit für alle Alben derselben Herkunft. Ohne Speicherzugriff folgt die Seite dem System.
- Umsetzung: CSS-Variablen; dunkle Werte einmal in der Media-Query für `:root:not([data-theme=light])` und
  einmal für `:root[data-theme=dark]` (erzeugt von `dark_css()`).

### 6.3 Großansicht

- Seit Version 1.11 die Web Component `<album-grossansicht>`, vollständig beschrieben in
  [GROSSANSICHT.md](GROSSANSICHT.md). Ihr Hell/Dunkel-Knopf meldet sich per Ereignis `album-thema`; der Rumpf
  schaltet dann um (GRUNDANSICHT 7.2).
- Öffnet per Klick/Enter auf ein Passepartout: Das Raster (`<album-raster>`, [RASTER.md](RASTER.md)) löst das
  Ereignis `album-grossansicht` aus, die Großansicht hört darauf (GRUNDANSICHT 7.1). Zeigt sofort die 1280er
  Vorschau, dann das große Bild, beide per `AlbumEinbettung.bildUrl`.
- Bedienung: Pfeile, Pfeiltasten, Wischen (nicht bei Pinch-Zoom), Esc, Klick neben das Bild, Zurück-Taste
  des Browsers. Fokus bleibt in der Großansicht und kehrt beim Schließen zum Auslöser zurück.
- „Speichern" lädt das große JPEG als `<Originalname>.jpg` (über Blob-URLs, höchstens 4 gleichzeitig).
- Bildgröße wird per JavaScript in die Bühne eingepasst, nie über die native Größe hinaus.
- **Ohne JavaScript** (seit Version 1.10): einfache Großansicht per CSS `:target` ([RASTER.md](RASTER.md) 5.2, 6),
  Aussehen wie mit JavaScript, aber ohne Zähler, „Speichern" und Hell/Dunkel-Knopf; Blättern und Schließen per
  Link, Panoramen werden übersprungen. Jedes Öffnen und Blättern ist ein Eintrag im Verlauf; kein Wischen,
  keine Tasten. Mit JavaScript bleibt eine Adresse mit `#gross-k` wirkungslos.

### 6.4 Stationen (Zeitleiste)

- Optionaler Abschnitt zwischen Kopf und Karte, gespeist aus `[[station]]` in Dateireihenfolge.
- Bedeutung: Stationen erzählen den Ablauf (z. B. Tagesinhalte, komplette Wanderungen) als reinen Text.
  Sie haben keine Koordinaten und sind bewusst **nicht** mit den Wegpunkten verknüpft; Wegpunkte sind eine
  lose Sammlung besuchter Orte auf der Karte.
- Felder: `name` (frei, z. B. „Tag 1"), `text`, `symbol`. `name` oder `text` muss gefüllt sein.
- Darstellung: senkrechte Linie, pro Eintrag eine Marke, `name` klein darüber, `text` darunter; max. 720 px.
- Seit Version 1.8 die Web Component `<album-stationen>` im einklappbaren Abschnitt `<album-abschnitt>`,
  vollständig beschrieben in [STATIONEN.md](STATIONEN.md). Ohne JavaScript sind die Stationen nicht zu sehen;
  stattdessen erscheint unter dem Kopf ein Hinweis, dass JavaScript ausgeschaltet ist (STATIONEN.md 10.1).
- **Symbole:** gemeinsame Tabelle in `widgets/gemeinsam/symbole.js` (Name → SVG-Inhalt 24×24, `null` =
  Aufzählungspunkt). `fotoalbum.py` liest sie über `symbole()`; Web Components zeichnen damit im Browser.
  Vorhanden: `punkt` (Standard), `start`, `haus`, `tasse`, `berg`, `bett`, `flagge` und `kamera` (seit Version
  1.7; dieselbe Tabelle nutzen die Halte der Wanderung, WANDERUNG.md Entscheidung 10). Kein Eintrag bekommt
  automatisch ein Symbol. Ein unbekannter Name ist ein Fehler, der die verfügbaren Namen nennt. Erweitern = eine
  Zeile in `symbole.js`.

### 6.5 Einklappbare Abschnitte

- Stationen, Karte (samt Wegpunkt-Liste) und jede Wanderung sind getrennt einklappbar, jeweils über eine Pille
  mit Pfeil.
- Standard: am Desktop offen, am Handy (≤ 700 px) zu. Bis zum ersten Klick folgt der Zustand der
  Fensterbreite, danach bleibt die Wahl. Der Zustand wird nicht gemerkt.
- Umsetzung: Component `<album-abschnitt>` (STATIONEN.md 7), für die Stationen seit Version 1.8, für die Karte
  seit Version 1.9. Die frühere Lösung ohne JavaScript (Checkbox, `klappbar()`) entfällt.

### 6.6 Karte

- Statisches Kartenbild 1500 × 1000 px (JPEG) aus Web-Mercator-Kacheln, beim Bauen geladen und eingebettet.
- Zoom automatisch: größte Stufe ≤ 15, bei der alle Wegpunkte in 76 % der Breite und 70 % der Höhe passen;
  ein einzelner Wegpunkt: Stufe 12. `zoom` überschreibt.
- Seit Version 1.9 die Web Component `<album-karte>` im einklappbaren Abschnitt `<album-abschnitt>`,
  vollständig beschrieben in [KARTE.md](KARTE.md). Ohne JavaScript ist die Karte nicht zu sehen; der Hinweis
  unter dem Kopf nennt sie (KARTE.md 10.1).
- Markierungen liegen über dem Bild (Position in Prozent), nummeriert in Dateireihenfolge.
  Wegpunkte, die weniger als 40 Kartenpixel auseinanderliegen, teilen sich eine Markierung („2 · 4").
- `art = "route"`: Polylinie in Dateireihenfolge (Luftlinie). `art = "punkte"`: keine Linie.
- Unter der Karte eine Liste mit Nummer, Text und Datum; ein Klick auf eine Markierung hebt den Eintrag in der
  Liste hervor und scrollt bei Bedarf hin. Hat kein Wegpunkt Text oder Datum, entfällt die Liste.
- Dunkelmodus: CSS-Filter auf dem Kartenbild. Quellenangabe unten rechts auf der Karte.
- Kachelabruf mit eigenem User-Agent, 2 parallele Verbindungen, Zwischenspeicher `~/.cache/fotoalbum/kacheln`
  (eine Datei je Kacheladresse, ohne Ablaufdatum). Seit Version 1.13 nennt der Bau, wie viele Kacheln neu geladen
  werden und wie viele aus dem Zwischenspeicher kommen, und warnt, wenn sich geladene Kacheln dort nicht ablegen
  lassen (sie würden sonst bei jedem Bau neu geladen).

### 6.7 Panorama

Vollständig beschrieben in [PANORAMA.md](PANORAMA.md): Konfiguration, Aufbereitung, Darstellung, Bedienung
(Maus und Finger), Schnittstelle der Web Component `<album-panorama>` und Prüfen. Kurz:

- Hochkant aufgenommene, seitwärts geschwenkte Panoramen (zylindrische Projektion) werden per WebGL entzerrt
  und lassen sich schwenken, neigen und zoomen; über die volle Breite des Rasters.
- Ohne JavaScript oder WebGL steht ein flacher Streifen im Raster. Panoramen sind nicht Teil der Großansicht.

### 6.8 Wanderungen

Seit Version 1.12 im Album, vollständig beschrieben in [WANDERUNG.md](WANDERUNG.md). Kurz:

- Je `[[wanderung]]` ein einklappbarer Abschnitt mit dem Titel als Pille, zwischen Karte und Raster, in der
  Reihenfolge der `album.toml`. Darin die Web Component `<album-wanderung>`: Karte mit Route aus eingebetteten
  Kacheln, Kennzahlen, Höhenprofil mit Regler, Fotos und Halte, ein- oder mehrtägig.
- Die Fotos der Tour verweisen auf `[[bild]]` (9.6); im Raster stehende Fotos werden wiederverwendet, die übrigen
  einmal eingebettet (5). Aus der Tour geöffnet, blättert die Großansicht durch die Fotos der Tour.
- Kacheln: je Wanderung eigener Kachelserver (`kacheln`, Standard OpenStreetMap) und eigene Quellenangabe,
  Zwischenspeicher und Abruf wie bei der Karte (6.6). Der Bau nennt Anzahl und Größe der Kacheln und wie viele
  davon neu geladen wurden.
- Ohne JavaScript ist von der Wanderung nichts zu sehen, auch nicht die Pille; der Hinweis unter dem Kopf nennt
  sie (WANDERUNG.md 13.1).

## 7. Entscheidungen mit Begründung

- **Großes Bild 4000 px statt Original:** hält die Datei handhabbar; die Originale liegen ohnehin separat.
- **HEIC → JPEG:** außer Safari zeigt kein verbreiteter Browser HEIC an.
- **Statische Karte statt Kartenbibliothek:** wahrt G1; Preis: nicht zoom- oder verschiebbar.
- **Dunkle Passepartouts im Dunkelmodus:** 36 weiße Flächen würden nachts blenden.
- **Einklappen per Component statt Checkbox** (seit Version 1.9): Die Checkbox war nur nötig, damit der
  Startzustand je Bildschirmgröße ohne JavaScript verschieden ist (G2). Stationen und Karte brauchen als Web
  Components ohnehin JavaScript (G2′).
- **Keine WebGL-Verkleinerung der Fotos:** Browser skalieren bereits gut; WebGL brächte Probleme mit
  Texturgrenzen, Farbprofilen, Pinch-Zoom und lokal geöffneten Dateien. (Empfehlung, vom Nutzer noch nicht
  bestätigt.)

## 8. Bekannte Lücken und Ungeprüftes

Geprüft wurde bisher nur mit künstlich erzeugten Testbildern in Chrome (Desktop- und Handy-Viewport,
Software-Rendering). **Nicht** geprüft:

- Echte iPhone-Panoramen hat der Nutzer selbst ausprobiert („sieht super aus und funktioniert"); welche
  Geräte und Browser, ist nicht dokumentiert. `PANO_BESCHNITT` = 0,77 bleibt eine Schätzung (so gewählt,
  dass 26 mm 54° ergibt), wurde aber nicht beanstandet.
- Fingersteuerung im Panorama (Schwenken, Neigen, Nachlauf): vom Nutzer am iPhone in Safari geprüft
  (Version 1.6, „fühlt sich gut an“). Zwei-Finger-Zoom dabei nicht ausdrücklich bestätigt; andere Touch-Geräte
  und Browser nicht geprüft
- Freigabe und Neuaufbau des Grafikkontexts: nur in Chrome mit Software-Rendering geprüft
- Abruf echter OpenStreetMap-Kacheln (nur gegen einen lokalen Ersatzserver getestet)
- ein Album in voller Größe (36 echte Fotos), Ladezeit und Speicherbedarf auf Handys
- Safari, Firefox, echte Mobilgeräte; lokales Öffnen auf dem iPhone (dort läuft JavaScript in der
  Dateien-Vorschau vermutlich nur eingeschränkt)
- Automatisierte Tests gibt es nur für Wanderung, Stationen, Karte, Raster und Großansicht
  (`widgets/<name>/pruefen.py`, WANDERUNG.md 16, STATIONEN.md 15, KARTE.md 15, RASTER.md 16, GROSSANSICHT.md 15). Die Testseiten der Web Components (ARCHITEKTUR.md 7) sind zum
  Ansehen gedacht; geprüft wurde das Panorama-Widget in Chrome mit Software-Rendering und vom Nutzer am iPhone (Safari).
- Wanderungs-Widget (Version 1.7): nur auf seiner Testseite in Chrome (Playwright) geprüft, Desktop- und
  Handybreite, hell und dunkel; Zwei-Finger-Zoom nur mit nachgestellten Touch-Ereignissen. Nicht geprüft: echte
  Geräte, Safari, Firefox, echte OpenStreetMap-Kacheln, lange Touren (WANDERUNG.md 15.5)
- Stationen-Widget und `<album-abschnitt>` (Version 1.8): nur in Chrome (Playwright) geprüft, Desktop- und
  Handybreite, hell und dunkel, ohne JavaScript; Aussehen pixelgleich mit Version 1.7. Nicht geprüft: Safari,
  Firefox, echte Geräte (STATIONEN.md 12)
- Karten-Widget (Version 1.9): nur in Chrome (Playwright) geprüft, Desktop- und Handybreite, hell und dunkel,
  ohne JavaScript; Aussehen pixelgleich mit Version 1.8. Nicht geprüft: Safari, Firefox, echte Geräte
  (KARTE.md 12)
- `[galerie]`, Raster-Widget und Großansicht ohne JavaScript (Version 1.10): nur in Chrome (Playwright) geprüft,
  Desktop- und Handybreite, hell und dunkel, mit und ohne JavaScript; Raster und Großansicht mit JavaScript
  pixelgleich mit Version 1.9. Nicht geprüft: Safari, Firefox, echte Geräte, Speicherbedarf mit vielen großen
  Bildern ohne JavaScript (RASTER.md 14)
- Großansicht als Web Component im Album (Version 1.11): nur in Chrome (Playwright) geprüft; geöffnete
  Großansicht pixelgleich mit Version 1.10 (Desktop, Handy, hell, dunkel; erstes, hochkantes und letztes Foto),
  Hell/Dunkel-Knopf über `album-thema`. Nicht geprüft: Safari, Firefox, echte Geräte, Speichern am iPhone
  (GROSSANSICHT.md 12)
- Wanderungen im Album (Version 1.12): `init` und Bau nur mit synthetischen GPX-Dateien, Testfotos und dem
  lokalen Kachelserver geprüft; Album in Chrome (Playwright) am Desktop und Handy, hell und dunkel, ohne
  JavaScript, Großansicht aus der Tour. Nicht geprüft: echte Touren und Fotos vom Handy (GPS-Genauigkeit,
  Zusammenfassen echter Mehrtagestouren), echte OpenStreetMap-Kacheln, Dateigröße bei langen Touren, Safari,
  Firefox, echte Geräte (WANDERUNG.md 15.6)

## 9. Geplant

### 9.1 Verlinkter Modus und `--self-contained` (angefragt, Entscheidungen offen)

Wunsch: Nur mit `--self-contained` werden die großen Bilder eingebettet. Ohne das Flag verweist die
Großansicht auf das Original im selben Pfad wie die HTML-Datei. Die Vorschaubilder bleiben immer eingebettet.

Bereits geklärt:

- Lazy Loading ergibt sich im verlinkten Modus von selbst (Laden erst beim Öffnen); sinnvoll ist das
  Vorladen des jeweils nächsten Bildes.
- Kein Qualitätsverlust; beim Zoomen steht mehr Auflösung bereit.

**Offen – vor der Umsetzung vom Nutzer zu entscheiden:**

1. HEIC im verlinkten Modus. Vorschlag: JPEG-Kopie in voller Auflösung in einem Unterordner für die Anzeige,
   „Speichern" liefert das Original. Alternative: HEIC direkt verlinken, Nicht-Safari-Browser sehen nur die
   1280er Vorschau.
2. Panoramen: Für `--self-contained` entschieden (eingebettet). Für den verlinkten Modus nicht ausdrücklich
   beantwortet; Empfehlung bleibt, sie auch dort einzubetten: lokal geöffnet verweigert WebGL nachgeladene
   Bilder als Textur (Annahme, nicht nachgetestet), und Originale überschreiten ohnehin die Texturgrenzen.
3. Original am Handy erst bei Zoom oder Speichern laden (die 1280er Vorschau ist dort etwa bildschirmscharf)
   oder immer sofort?
4. WebGL-Verkleinerung weglassen (Empfehlung: ja)?
5. Verlinkte Originale tragen EXIF inkl. GPS (Konflikt mit G3). Akzeptieren oder bereinigte Kopien erzeugen?

Vorgesehenes Detail: Die HTML-Datei liegt im Bilderordner und nutzt relative, URL-kodierte Pfade; liegt die
Ausgabe per `-o` woanders, bricht der verlinkte Modus mit Fehlermeldung ab.

### 9.2 Route aus GPX-Datei (erledigt mit Version 1.12)

Wegpunkte entlang eines GPX-Tracks verbinden statt per Luftlinie. Noch nicht spezifiziert.

Wird durch das Wanderungs-Widget (9.5) ersetzt und ist erledigt, sobald dieses umgesetzt ist. Die
Wegpunkte-Karte (6.6) selbst bekommt keine GPX-Route.

### 9.3 Panorama (zurückgestellt)

Vom Nutzer vorerst abgelehnt, bei Bedarf wieder aufgreifen: bildschirmfüllende Ansicht und „Speichern".
Ausdrücklich nicht gewünscht: quer gehaltene und senkrecht geschwenkte Panoramen, mehr als 8192 px Breite.

### 9.4 Mögliche weitere Punkte (nicht beauftragt)

- Grundfarbe pro Album wählbar
- Automatisierte Tests (siehe AGENTS.md)

### 9.5 Wanderungen aus GPX-Dateien (seit Version 1.12 umgesetzt)

Eigener Abschnitt pro Wanderung mit Karte, Höhenprofil, Regler, Fotos und Halten, ein- oder mehrtägig.
Vollständig beschrieben in [WANDERUNG.md](WANDERUNG.md). Seit Version 1.7 gibt es die Component
`<album-wanderung>` und die Aufbereitung in `fotoalbum.py`; seit Version 1.12 ist `[[wanderung]]` in der
`album.toml` verwendbar und `init` schlägt Wanderungen aus GPX-Dateien vor (6.8, WANDERUNG.md 15.6).

Die Symbol-Tabelle (`widgets/gemeinsam/symbole.js`) hat seit Version 1.7 die Symbole `start`, `tasse`, `berg`, `bett`, `flagge` und
`kamera`; sie stehen schon den Stationen (6.4) zur Verfügung.

### 9.6 Bilder zentral, Widgets verweisen (`[galerie]` seit Version 1.10 umgesetzt)

Für die Umsetzung präzisiert in [GRUNDANSICHT.md](GRUNDANSICHT.md) (Bildnummern, `id`s, HTML der Grundansicht).

Fotos werden einmal als `[[bild]]` definiert. Widgets verweisen über den Dateinamen darauf.

- Am `[[bild]]` steht nur, was zum Foto selbst gehört: `datei`, `unterschrift`, `datum`, `panorama`,
  `panorama_bildwinkel`. Neue Widgets fügen dort keine Schlüssel hinzu.
- Was nur in einem Widget gilt, steht am Verweis dieses Widgets. Ein Verweis darf `unterschrift` ersetzen.
- Verweis ist der Wert von `datei`, genau so geschrieben.
- Zuordnungen, die aus EXIF-Daten berechnet werden (z. B. Fotos zu einer Wanderung), schreibt `init` in die
  `album.toml`. Beim Bauen wird dafür kein EXIF ausgewertet. So kann man alles vor dem Bauen prüfen und ändern.

**Galerie (das Fotoraster):**

- Neue, optionale Tabelle `[galerie]` mit `bilder`: Inhalt und Reihenfolge des Rasters. Ein Eintrag ist ein
  Dateiname oder eine Tabelle mit `bild` und `unterschrift`:

  ```toml
  [galerie]
  bilder = [
    "IMG_1300.jpg",
    { bild = "IMG_1234.jpg", unterschrift = "Andere Unterschrift im Raster" },
  ]
  ```

- Fehlt `[galerie]`, zeigt das Raster alle `[[bild]]` in Dateireihenfolge, wie bisher (G6).
- `init` schreibt keine `[galerie]`.
- Der Fuß „N Fotos" und der Zähler der Großansicht zählen nur die Galerie.
- Aus dem Raster geöffnet, blättert die Großansicht in der Reihenfolge der Galerie. Aus einem anderen Widget
  geöffnet, in dessen Reihenfolge.

**Prüfungen beim Bauen:**

- Ein Verweis auf eine Datei, die es in `[[bild]]` nicht gibt, ist ein Fehler.
- Dasselbe Bild zweimal in `[galerie]` ist ein Fehler.
- Steht dieselbe `datei` mehrfach in `[[bild]]`, ist das nur dann ein Fehler, wenn ein Verweis darauf zeigt.
  Ohne Verweise bleibt es erlaubt wie bisher (G6).
- Ein `[[bild]]`, auf das nichts verweist, ergibt eine Warnung. Es wird nicht verarbeitet und nicht
  eingebettet. Das kann nur mit `[galerie]` passieren.

**Einbetten:**

- Jedes Bild wird einmal verarbeitet und einmal eingebettet, egal wie viele Widgets darauf verweisen.
- Die Vorschauen stecken wie bisher im `<img>` des Rasters. Widgets, die ohnehin nur mit JavaScript laufen
  (z. B. die Wanderung), holen sie sich von dort.
- Bilder, die nicht im Raster stehen, bekommen einen eigenen Datenblock.

**Bei der Umsetzung anzupassen:** Abschnitte 4, 5, 6.1 und 6.3 sowie README.md (Konfiguration und der Satz
zur Reihenfolge der `[[bild]]`-Blöcke).

### 9.7 Rumpfseite und Web Components (entschieden, nicht umgesetzt)

Die Seite wird aus einer Rumpfseite mit den Daten als JSON und Widgets als Web Components zusammengesetzt; nur
benutzte Widgets kommen in die Datei. Alle bisherigen Teile werden Web Components, G2 entfällt zugunsten von
G2′. Beschrieben in [ARCHITEKTUR.md](ARCHITEKTUR.md). Begonnen wird mit dem Panorama-Widget.
