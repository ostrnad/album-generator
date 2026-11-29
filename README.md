# fotoalbum.py

Erzeugt aus einem Ordner mit Fotos ein Familien-Fotoalbum als **eine einzige HTML-Datei**. Bilder, Schrift,
CSS und JavaScript sind eingebettet; neben der HTML-Datei gibt es keine weiteren Dateien.

Ausgelegt auf etwa 30–40 Bilder pro Album, für Desktop und Handy, mit hellem und dunklem Design.

Stand: Version `1.13`.

## Voraussetzungen

- Python 3.11 oder neuer
- `pip install pillow pillow-heif`
- das ganze Repository: `fotoalbum.py` braucht das Verzeichnis `widgets/` daneben (dort liegen die Web
  Components, die der Bau in die HTML-Datei einbettet; siehe [ARCHITEKTUR.md](ARCHITEKTUR.md))
- Internetzugang beim Bauen, falls das Album eine Karte oder eine Wanderung enthält (einmalig, für die
  Kartenkacheln)

## Benutzung

```
python fotoalbum.py init  <Bilderordner>
python fotoalbum.py build <Bilderordner>/album.toml
```

**Schritt 1 – `init`** liest alle JPEG- und HEIC-Bilder im Ordner und schreibt `album.toml` hinein:

- Titel (vorbelegt mit dem Ordnernamen), Untertitel, Datum oder Zeitraum (vorbelegt aus den Aufnahmedaten)
- ein `[[bild]]`-Block pro Bild, sortiert nach Aufnahmezeit
- `[[wegpunkt]]`-Blöcke aus den GPS-Daten der Fotos, falls vorhanden
- ein auskommentiertes Beispiel für `[[station]]`
- `[[wanderung]]`-Blöcke aus den GPX-Dateien im Ordner, falls vorhanden: eine Datei je Etappe (Tag); Dateien an
  aufeinanderfolgenden Tagen, deren Start am Ziel des Vortags liegt, werden eine mehrtägige Tour. Fotos mit GPS
  bis 200 m neben der Route stehen als `[[wanderung.foto]]` darunter; dazu eine Schätzung, wie viele
  Kartenkacheln die Tour braucht ([WANDERUNG.md](WANDERUNG.md) 3.3, 3.4)
- `panorama = true` bei sehr breiten Bildern, dazu `panorama_bildwinkel` mit dem aus den EXIF-Daten
  berechneten Wert

Eine vorhandene `album.toml` wird nur mit `--force` überschrieben.

**Schritt 2 – `build`** liest die Konfiguration und schreibt die HTML-Datei, standardmäßig `album.html`
neben der Konfiguration. Mit `-o <Pfad>` oder dem Schlüssel `ausgabe` lässt sich das Ziel ändern.

## Konfiguration (`album.toml`)

```toml
titel = "Sommer an der Nordsee"
untertitel = "Zwei Wochen Föhr"        # optional

# Entweder ein einzelnes Datum ODER ein Zeitraum, beides optional
# datum = 2026-07-12
datum_von = 2026-07-12
datum_bis = 2026-07-26

ausgabe = "album.html"

[einstellungen]
vorschau_klein = 480          # lange Kante in px: Bilder im Raster
vorschau_gross = 1280         # lange Kante: scharfe Displays, Sofortbild der Großansicht
vollbild = 4000               # lange Kante des großen Bildes (Großansicht, Speichern)
qualitaet_vorschau = 80       # JPEG-Qualität
qualitaet_vollbild = 88
bilddatum_anzeigen = true     # Datum des einzelnen Bildes in der Großansicht
panorama_breite = 8192        # maximale Breite eines Panoramas in px
panorama_bildwinkel = 54.0    # senkrechter Bildwinkel in Grad, falls EXIF keine Brennweite liefert

[[bild]]
datei = "IMG_0001.HEIC"       # relativ zur album.toml
unterschrift = "Ankunft mit der Fähre"   # optional
datum = 2026-07-12            # optional

[[bild]]
datei = "IMG_0042.HEIC"
panorama = true               # schwenkbares, entzerrtes Panorama über die volle Breite
panorama_bildwinkel = 54.3    # von init aus EXIF berechnet; fehlt die Zeile, gilt EXIF, sonst [einstellungen]

[galerie]                     # optional: Fotos des Rasters und ihre Reihenfolge
bilder = [
  "IMG_0042.HEIC",
  { bild = "IMG_0001.HEIC", unterschrift = "Andere Unterschrift im Raster" },
]

[[station]]                   # optional: Zeitleiste zwischen Kopf und Karte
name = "Ferienwohnung"        # frei, z. B. "Tag 1" oder ein Datum
text = "Dorfstraße 1 in Musterdorf"
symbol = "haus"               # optional: punkt (Standard), start, haus, tasse, berg, bett, flagge, kamera

[[station]]
name = "Tag 1"
text = "Wanderung zum See"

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

[[wanderung]]                 # optional: eigener Abschnitt mit Karte, Höhenprofil, Fotos und Halten
titel = "Über den Grat zur Alpe"   # Pflicht
zoom_stufen = [0, 2, 3]       # optional: drei Stufen, relativ zur Stufe, bei der die Route ganz ins Bild passt
grundkarte = true             # optional: false = nur die Route, ohne Kartenkacheln
kachel_qualitaet = 70         # optional: JPEG-Qualität der Kacheln, 30–95
eigene_kennzahlen = false     # optional: true = Kennzahlen selbst berechnen statt aus den Bergfex-Angaben
# kacheln = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
# quelle = "© OpenStreetMap-Mitwirkende"

  [[wanderung.etappe]]        # eine pro Tag, mindestens eine
  gpx = "tag1.gpx"            # Pflicht, relativ zur album.toml
  titel = "Tag 1"             # optional
  datum = 2026-08-04          # optional
  von = "Parkplatz"           # optional: wird zum Start
  bis = "Berghütte"           # optional: wird zur Übernachtung bzw. zum Ziel

  [[wanderung.halt]]          # optional: Ort an der Route
  etappe = 1
  km = 2.7                    # Position entlang der Etappe – oder statt km: lat/lon
  titel = "Rast"
  text = "Brotzeit mit Blick ins Tal"
  symbol = "tasse"

  [[wanderung.foto]]          # Foto der Tour, schreibt init
  bild = "IMG_0001.HEIC"      # Dateiname wie in [[bild]]
  etappe = 1
  km = 3.4
  unterschrift = "Fast oben"  # optional, ersetzt die Unterschrift des Bildes
```

- Ohne `[galerie]` ist die Reihenfolge der `[[bild]]`-Blöcke die Reihenfolge im Album; ein gelöschter Block
  lässt das Bild weg.
- Mit `[galerie]` stehen nur die dort genannten Bilder im Raster, in der Reihenfolge von `bilder`. Ein Eintrag
  ist der Dateiname, genau wie bei `datei`, oder eine Tabelle mit `bild` und `unterschrift`, wenn die
  Unterschrift im Raster anders sein soll (auch `""`, um sie wegzulassen). Bilder, die dort fehlen, werden nicht
  eingebettet; `build` nennt sie. Einzelheiten in [RASTER.md](RASTER.md).
- Der Untertitel darf mehrzeilig sein: `untertitel = "Erste Zeile\nZweite Zeile"` oder als TOML-Block in
  drei Anführungszeichen. Zeilenumbrüche werden übernommen.
- Datumsangaben gehen als TOML-Datum (`2026-07-12`) oder als Text (`"12.07.2026"`).
- Stationen und Wegpunkte sind getrennte Dinge: Stationen erzählen den Ablauf als Text (ohne Koordinaten),
  Wegpunkte markieren ausgewählte Orte auf der Karte. Bei einer Station muss `name` oder `text` gefüllt sein.
- Die Karte erscheint, sobald es mindestens einen `[[wegpunkt]]` gibt und `anzeigen = true` ist.
- Jede `[[wanderung]]` wird ein eigener Abschnitt zwischen Karte und Raster. Ihre Fotos sind `[[bild]]`-Einträge;
  Tour und Raster sind unabhängig: Ein Foto nur in der Tour zeigen = in `[galerie]` weglassen. Halte haben
  entweder `km` oder `lat`/`lon` (höchstens 200 m von der Route). Bei mehrtägigen Touren braucht jedes Foto
  `etappe`. Alle Schlüssel und Fehlerfälle: [WANDERUNG.md](WANDERUNG.md) 3.

## Was die erzeugte Seite kann

- **Raster** im Passepartout-Design: 3 Spalten am Desktop, 2 am Handy, Bildunterschriften unter dem Bild
- **Galerie:** Mit `[galerie]` bestimmt man, welche Fotos in welcher Reihenfolge im Raster stehen
  ([RASTER.md](RASTER.md))
- **Großansicht** mit Blättern (Pfeile, Tastatur, Wischen), Zähler, Unterschrift, Datum und „Speichern"
  ([GROSSANSICHT.md](GROSSANSICHT.md))
- **Hell/Dunkel** nach Systemeinstellung, mit Umschalter; die Wahl wird im Browser gemerkt
- **Stationen** als Zeitleiste mit Symbol pro Eintrag ([STATIONEN.md](STATIONEN.md)); brauchen JavaScript
- **Einklappbar:** Stationen, Karte und Wanderungen lassen sich getrennt ein- und ausklappen; am Desktop sind sie
  standardmäßig offen, am Handy zu
- **Karte** als eingebettetes Bild mit nummerierten Wegpunkten, wahlweise als Route verbunden
  ([KARTE.md](KARTE.md)); braucht JavaScript
- **Wanderungen** aus GPX-Dateien: Karte mit Route zum Zoomen und Verschieben, Kennzahlen (aus den
  Bergfex-Angaben, sonst selbst berechnet), Höhenprofil mit Regler, Fotos und Halte; mehrtägige Touren mit
  Tag-Schalter ([WANDERUNG.md](WANDERUNG.md)); einklappbar wie die Karte; braucht JavaScript
- **Panorama** ([PANORAMA.md](PANORAMA.md)): hochkant aufgenommene, seitwärts geschwenkte Panoramen werden per WebGL entzerrt; Ziehen
  schwenkt, Plus/Minus, Doppelklick oder zwei Finger zoomen
- **Ohne JavaScript** bleiben Raster, Unterschriften, eine einfache Großansicht (öffnen, blättern, schließen)
  und Hell/Dunkel nach System erhalten; Stationen,
  Karte und Wanderungen fehlen dann, ein Hinweis unter dem Kopf sagt das

## Testseiten der Widgets

`python widgets/testseiten.py <Ordner>` erzeugt für jedes Widget eine Testseite mit synthetischen Testdaten
(hell/dunkel, Handy- und Desktopbreite, ohne JavaScript) und ein kleines Beispielalbum. Dazu kommt unter `album/`
ein Gesamtalbum, das alle Widgets mit synthetischen Daten in einem normalen Album zeigt. Bei jedem Push
veröffentlicht ein Workflow sie auf GitHub Pages, je Branch in einem eigenen Ordner. Dafür muss Pages in den
Einstellungen des Repositorys auf den Branch `gh-pages` (Ordner `/`) stehen.

## Wissenswertes

- **Dateigröße:** Mit 36 echten Fotos sind grob 100–200 MB zu erwarten. Kleiner wird die Datei über
  `vollbild` und `qualitaet_vollbild`.
- **Metadaten:** EXIF-Daten der Fotos, auch GPS-Positionen, werden nicht in die HTML-Datei übernommen.
  Wegpunkte dagegen stehen bewusst mit Koordinaten in der Datei.
- **HEIC:** wird für alle Größen in JPEG umgewandelt; „Speichern" liefert `<Name>.jpg`.
- **Gemerktes Design:** gilt für alle Alben derselben Herkunft (Domain). Bei lokal geöffneten Dateien hängt
  es vom Browser ab; im Zweifel folgt die Seite der Systemeinstellung.
- **Route:** Die Wegpunkte werden per Luftlinie verbunden, nicht entlang von Straßen.
- **Karte und Wanderungen:** Die Kacheln werden unter `~/.cache/fotoalbum/kacheln` zwischengespeichert; ein
  erneuter Bau lädt nur Kacheln, die dort noch fehlen (z. B. nach geänderten Wegpunkten, `zoom_stufen` oder
  `kacheln`). Der Bau nennt, wie viele neu geladen werden und wie viele aus dem Zwischenspeicher kommen, etwa
  `Karte: 35 Kacheln (Zoomstufe 13) aus dem Zwischenspeicher`. Erscheint eine Warnung, dass sich Kacheln nicht
  ablegen lassen, fehlen Schreibrechte oder Platz in diesem Ordner; dann wird bei jedem Bau neu geladen. In
  Umgebungen, die `~/.cache` nicht behalten (Container, CI), wird ebenfalls jedes Mal neu geladen.
- **Wanderungen und Dateigröße:** Alle Kacheln einer Tour stecken in der Datei; `init` schätzt ihre Zahl, der Bau
  nennt sie genau. Weniger Kacheln: kleinere `zoom_stufen`, `grundkarte = false` oder eine niedrigere
  `kachel_qualitaet`. OpenStreetMap erlaubt kein massenhaftes Herunterladen; bei vielen oder langen Touren besser
  einen eigenen Kachelserver in `kacheln` eintragen.
- **Wanderungen und Metadaten:** Im Album steht nur die Position eines Fotos auf der Route (Etappe und km), keine
  GPS-Koordinate. Die Route selbst ist mit Koordinaten in der Datei, wie die Wegpunkte.

## Bekannte Lücken

Nicht getestet sind bisher: echte OpenStreetMap-Kacheln, ein Album in
voller Größe, echte Handys sowie Safari und Firefox. Details und geplante Erweiterungen stehen in
[SPEC.md](SPEC.md).

## Lizenzhinweise

- Eingebettete Schrift: Bricolage Grotesque, SIL Open Font License 1.1
- Kartendaten: © OpenStreetMap-Mitwirkende (ODbL); die Nutzungsbedingungen des Kachelservers beachten