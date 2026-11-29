# WANDERUNG – Das Wanderungs-Widget

**Stand: umgesetzt und an die `album.toml` angeschlossen (Widget seit Version 1.7, im Album seit 1.12).** Die
Web Component `<album-wanderung>` liegt in `widgets/wanderung/`, die Aufbereitung in `fotoalbum.py`
(`wanderung_daten` und Hilfsfunktionen), der Vorschlag in `init` in `wanderungen_vorschlagen`. Wie der Anschluss
umgesetzt ist, steht in Abschnitt 15.6.

Dieses Dokument beschreibt, was das Widget tut und wie es aussieht. Es baut auf dem Grunddesign in
[DESIGN.md](DESIGN.md) auf, auf den Grundsätzen G1–G6 in [SPEC.md](SPEC.md) und auf der Architektur aus
Rumpfseite und Web Components in [ARCHITEKTUR.md](ARCHITEKTUR.md). Vorlage für das Aussehen sind die Entwürfe
„Wanderung" und „Mehrtägig" im Design-Artefakt.

## 1. Zweck

Eine Wanderung erscheint im Album als eigener Abschnitt. Er zeigt eine Karte mit der Route, ein Höhenprofil,
die Fotos der Tour und die Halte unterwegs. Man kann die Tour mit einem Regler abgehen.

- Eine Tour dauert einen oder mehrere Tage. Ein Album kann mehrere Wanderungen enthalten.
- Alles steckt in der einen HTML-Datei, auch die Kartenkacheln. Das Widget funktioniert offline.
- Das Format ist neu. Es gibt keine älteren Wanderungs-Formate, die weiter gelten müssen.

## 2. Begriffe

| Begriff | Bedeutung |
|---|---|
| Wanderung | eine ganze Tour, ein Abschnitt im Album |
| Etappe | ein Tag der Tour, mit einer eigenen GPX-Datei; eine eintägige Tour hat genau eine |
| Halt | ein Ort an der Route mit Titel, Text und Symbol, z. B. Rast oder Gipfel |
| Eintrag | ein Foto oder ein Halt der Tour |
| Ansicht | bei mehrtägigen Touren „Gesamt" oder ein einzelner Tag |

## 3. Konfiguration

```toml
[[wanderung]]
titel = "Über den Grat zur Alpe"
zoom_stufen = [0, 2, 3]       # relativ zur Stufe, bei der die Route ganz ins Bild passt
grundkarte = true             # false = nur die Route, ohne Kartenkacheln
kachel_qualitaet = 70         # 30–95
eigene_kennzahlen = false     # true = Kennzahlen selbst berechnen statt aus Bergfex
kacheln = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"   # Kachelserver für den Bau
quelle = "© OpenStreetMap-Mitwirkende"                       # Quellenangabe auf der Karte

  [[wanderung.etappe]]        # eine pro Tag
  gpx = "tag1.gpx"
  titel = "Tag 1"
  datum = "2026-08-04"
  von = "Parkplatz"           # wird zum Start
  bis = "Berghütte"           # wird zur Übernachtung bzw. zum Ziel

  [[wanderung.halt]]
  etappe = 1
  km = 2.7                    # Position entlang der Etappe
  titel = "Rast"
  text = "Brotzeit mit Blick ins Tal"
  symbol = "tasse"

  [[wanderung.halt]]
  lat = 47.4123               # statt km: Koordinate, z. B. aus OpenStreetMap
  lon = 11.0456
  titel = "Gipfel"
  symbol = "berg"

  [[wanderung.foto]]          # Verweis auf ein [[bild]], schreibt init
  bild = "IMG_1234.jpg"       # Dateiname wie in [[bild]]
  etappe = 1
  km = 3.4                    # Position entlang der Etappe
  unterschrift = "Fast oben"  # optional, ersetzt die Unterschrift des Bildes

[[bild]]
datei = "IMG_1234.jpg"
unterschrift = "Letzter Anstieg vor dem Grat"
```

Die Fotos sind zentral als `[[bild]]` definiert. Die Wanderung verweist nur darauf (SPEC 9.6).

### 3.1 Schlüssel

`[[wanderung]]`

| Schlüssel | Standard | Regel |
|---|---|---|
| `titel` | – | Pflicht |
| `zoom_stufen` | `[0, 2, 3]` | genau drei ganze Zahlen ab 0, aufsteigend; relativ, siehe 7.1 |
| `grundkarte` | `true` | |
| `kachel_qualitaet` | `70` | 30–95 |
| `eigene_kennzahlen` | `false` | `true` = Kennzahlen selbst berechnen, auch wenn Bergfex-Werte da sind (4.3) |
| `kacheln` | OpenStreetMap | Adresse des Kachelservers mit `{z}`, `{x}`, `{y}` (4.5) |
| `quelle` | `"© OpenStreetMap-Mitwirkende"` | Quellenangabe auf der Karte |

`[[wanderung.etappe]]` – mindestens eine pro Wanderung

| Schlüssel | Standard | Regel |
|---|---|---|
| `gpx` | – | Pflicht; Pfad relativ zur `album.toml`; die Datei muss existieren und Punkte enthalten |
| `titel` | `"Tag n"` | |
| `datum` | kein Datum | Datum wie sonst in der `album.toml`; `init` schreibt es (3.3) |
| `von`, `bis` | – | optional |

`[[wanderung.halt]]`

| Schlüssel | Standard | Regel |
|---|---|---|
| `km` | – | Position entlang der Etappe; zwischen 0 und der Länge der Etappe |
| `lat`, `lon` | – | Position als Koordinate, z. B. aus OpenStreetMap kopiert; nur beide zusammen |
| `etappe` | `1` | die Etappe muss existieren; bei `lat`/`lon` optional, siehe unten |
| `titel`, `text` | – | eines von beiden muss gefüllt sein |

Ein Halt hat **entweder** `km` **oder** `lat`/`lon`, nie beides und nie keins.

Mit `lat`/`lon` sucht der Bau den nächsten Punkt der Route und nimmt dessen Etappe und km:

- Der Punkt muss höchstens 200 m von der Route entfernt sein (`HALT_ABSTAND_M`, Konstante), sonst Fehler.
- Ohne `etappe` wird in allen Etappen gesucht. Mit `etappe` nur in dieser. Das hilft, wenn die Route an
  derselben Stelle zweimal vorbeiführt.
- Sind zwei Routenpunkte gleich nah, gilt der frühere.
- Im Album steht danach nur Etappe und km, nicht die Koordinate.
| `symbol` | `punkt` | ein Name aus der gemeinsamen Symbol-Tabelle (Entscheidung 10) |

`[[wanderung.foto]]`

| Schlüssel | Standard | Regel |
|---|---|---|
| `bild` | – | Pflicht; ein `datei`-Wert aus `[[bild]]`; kein Panorama |
| `etappe` | `1` | die Etappe muss existieren; bei mehrtägigen Touren Pflicht |
| `km` | – | Pflicht; zwischen 0 und der Länge der Etappe |
| `unterschrift` | Unterschrift des Bildes | optional |

`[[bild]]` bekommt keine neuen Schlüssel.

### 3.2 Fehler

Diese Fälle brechen den Bau mit einer klaren Meldung ab, die sagt, was zu tun ist:

- unbekannter Schlüssel in `[[wanderung]]`, `[[wanderung.etappe]]`, `[[wanderung.halt]]` oder
  `[[wanderung.foto]]`
- ungültige Zoomstufen, fehlende oder leere GPX-Datei, unbekanntes Symbol
- `km` jenseits der Etappenlänge
- Halt mit `km` und `lat`/`lon` zugleich, mit keinem von beiden oder nur mit `lat` oder nur `lon`
- Halt mit `lat`/`lon` weiter als 200 m von der Route
- `[[wanderung.foto]]` ohne `etappe` bei einer mehrtägigen Tour
- Verweis auf ein Bild, das es nicht gibt, oder auf ein Panorama
- dasselbe Bild zweimal in derselben Wanderung

Unbekannte Schlüssel an `[[bild]]` bleiben erlaubt wie bisher (G6).

### 3.3 Was `init` schreibt

Die Zuordnung der Fotos passiert in `init`, nicht beim Bauen. So sieht und ändert man sie in der `album.toml`,
bevor die Seite entsteht.

- `init` sucht `.gpx`-Dateien im Ordner (nicht in Unterordnern, ohne versteckte Dateien).
- Wie die Dateien zu Wanderungen zusammengefasst werden: Abschnitt 3.4.
- Jede GPX-Datei wird eine Etappe. Reihenfolge: nach der ersten Zeit in der Datei, sonst nach Dateinamen.
- Als `titel` der Wanderung schreibt `init` den Namen aus der ersten GPX-Datei der Wanderung (`trk/name`,
  sonst `metadata/name`). Gibt es keinen, nimmt `init` den Dateinamen ohne Endung.
- Je Etappe schreibt `init` `gpx`, `titel = "Tag n"` und `datum`. `von` und `bis` stehen auskommentiert da.
- `datum` kommt aus der ersten Zeitangabe der GPX-Datei, umgerechnet wie in 3.4. Hat die Datei keine
  Zeitangaben, nimmt `init` das Aufnahmedatum des ersten Fotos der Etappe (nach km) und schreibt einen
  Kommentar dazu, z. B. `datum = 2026-08-04   # aus Foto IMG_1234.jpg, nicht aus der GPX-Datei`. Gibt es
  auch kein Foto mit Datum, fehlt die Zeile.
- Beim Bauen wird ein fehlendes Datum nicht nachgeholt. Fehlt es, entfällt es an allen Stellen im Widget.
- Jedes Foto mit GPS kommt zum nächsten Routenpunkt aller Etappen, wenn er höchstens 200 m entfernt ist
  (`FOTO_ABSTAND_M`, eine Konstante wie `WEGPUNKT_RADIUS_KM`). Dafür schreibt `init` einen
  `[[wanderung.foto]]`-Block mit `bild`, `etappe` und `km` (auf 0,1 km gerundet).
- Fotos weiter weg, Fotos ohne GPS und Panoramen bekommen keinen Block.
- Die Blöcke stehen nach Etappe und km sortiert.
- Für Halte steht ein auskommentiertes Beispiel da.
- `init` schreibt keine `[galerie]`. Alle Fotos stehen also auch im Raster.

**Kachel-Schätzung:** Für jede Wanderung zählt `init`, wie viele Kacheln die Karte mit den Standard-Zoomstufen
braucht, und schätzt die Größe (Anzahl mal etwa 20 KB). Dafür wird nichts heruntergeladen; die Anzahl
ergibt sich aus der Route allein. `init` gibt beides aus und schreibt es als Kommentar an den
`[[wanderung]]`-Block, z. B. `# Karte: etwa 640 Kacheln, etwa 13 MB`. Ändert man danach `zoom_stufen`, stimmt
die Zahl nicht mehr; die genaue nennt der Bau.

Danach kann man Blöcke löschen, ändern oder von Hand ergänzen. Ein erneutes `init --force` überschreibt die
ganze Datei, wie bisher.

### 3.4 GPX-Dateien zu Wanderungen zusammenfassen

Das ist eine Automatik in `init`. Sie darf sich irren; das Ergebnis wird ohnehin von Hand geprüft und bei
Bedarf zusammengelegt oder getrennt.

- **Tag einer Datei:** der Kalendertag ihrer ersten Zeit, in geschätzter Ortszeit. Die Ortszeit ist UTC plus
  eine Stunde je 15 Grad östlicher Länge des ersten Punkts (westlich entsprechend minus). Fürs Datum reicht
  das, weil keine Wanderung um Mitternacht beginnt. Keine weitere Abhängigkeit.
- **Reihenfolge:** Die Dateien werden nach ihrer ersten Zeit sortiert. Jede wird mit der direkt davor
  verglichen.
- **Zusammenfassen:** Eine Datei wird die nächste Etappe der vorigen Wanderung, wenn
  - ihr Tag direkt auf den Tag der vorigen Datei folgt und
  - ihr Start höchstens 250 m vom Ziel der vorigen Datei entfernt liegt (`ETAPPEN_ABSTAND_M`, Konstante).
- **Ausnahme:** Sind beide Dateien Rundtouren, werden sie nicht zusammengefasst. Rundtour heißt: Start und
  Ziel liegen höchstens 250 m auseinander. Sonst würden Tagestouren ab derselben Unterkunft zu einer Tour.
  Eine Runde ab der Hütte mitten in einer Hüttentour stört nicht, weil der Tag davor und der Tag danach
  keine Rundtouren sind.
- Sonst beginnt mit der Datei eine neue Wanderung.
- Dateien ohne Zeitangaben werden je eine eigene Wanderung.
- Zwei Dateien am selben Tag werden nicht zusammengefasst. Eine Etappe ist genau eine GPX-Datei.

## 4. Aufbereitung beim Bauen

### 4.1 GPX lesen

- Gelesen werden Spuren (`trk`/`trkseg`/`trkpt`). Gibt es keine, dann Routen (`rte`/`rtept`).
- Höhe (`ele`) und Zeit (`time`) sind optional. Der XML-Namensraum spielt keine Rolle.
- Eine GPX-Datei ist immer genau eine Tour und wird vorerst nur mit **einer Spur** (`trk`) ausgewertet.
  Enthält sie mehrere Spuren, gibt der Bau eine Meldung aus (welche Datei, wie viele Spuren) und verwendet
  nur die erste; der Bau bricht nicht ab. Dasselbe gilt für `init` (3.4).
- Eine Spur kann aus mehreren Stücken (`trkseg`) bestehen. Das entsteht z. B., wenn die Aufzeichnung
  pausiert wurde. Die Stücke werden in der Reihenfolge der Datei zu einer Route aneinandergehängt.
- Auf der Karte wird die Lücke zwischen zwei Stücken nicht mit einer Linie überbrückt. Sonst gibt es keinen
  Hinweis auf die Unterbrechung; Kilometer und Höhenprofil laufen einfach weiter.
- Die Strecke der eigenen Berechnung zählt die Lücke nicht mit.
- Für `init` (3.4) ist der Start der erste Punkt des ersten Stücks, das Ziel der letzte Punkt des letzten
  (jeweils in der ersten Spur).

### 4.2 Route vereinfachen

- Jede Etappe wird auf höchstens etwa 1500 gleichmäßig verteilte Punkte gebracht, mit mindestens 10 m
  Abstand.
- Fehlende Höhen und Zeiten werden entlang der Strecke aus den Nachbarpunkten ergänzt.

### 4.3 Kennzahlen

Bergfex ist das übliche Werkzeug zum Aufzeichnen. Die Kennzahlen sollen mit denen in der Bergfex-Webanwendung
übereinstimmen. Deshalb gilt je Etappe:

- **Standard:** Strecke, Aufstieg, Abstieg, höchster Punkt und Dauer kommen aus den Bergfex-Angaben in der
  GPX-Datei (`TrackStatsExtension`). Sie werden unverändert übernommen.

  Bergfex schreibt die Angaben als `trk/extensions/gpxtrkx:TrackStatsExtension` (Namensraum
  `http://www.garmin.com/xmlschemas/TrackStatsExtension/v1`), einmal je Spur. Zuordnung (festgestellt an
  der Beispieldatei, Entscheidung 15):

  | Kennzahl | Feld | Einheit |
  |---|---|---|
  | Strecke | `Distance` | Meter |
  | Aufstieg | `Ascent` | Meter |
  | Abstieg | `Descent` | Meter |
  | Höchster Punkt | `MaxElevation` | Meter |
  | Dauer | `TotalElapsedTime` | Sekunden, Gesamtzeit mit Pausen |

  Nicht verwendet werden `MovingTime` (Bewegungszeit ohne Pausen; Bergfex zeigt sie zusätzlich an, für das
  Album ist laut Nutzer nur die Gesamtzeit wichtig), `MinElevation`, `MovingSpeed`, `MaxSpeed` und
  `Calories`. Werte sind Dezimalzahlen mit Punkt (`8051.00`).
- **Fehlen die Bergfex-Angaben** oder einzelne Werte darin, wird der fehlende Wert selbst berechnet (unten).
  Der Bau nennt die betroffenen Etappen.
- **`eigene_kennzahlen = true`:** Alle Werte werden selbst berechnet, auch wenn Bergfex-Angaben da sind.

Eigene Berechnung:

- **Strecke:** Summe der Abstände zwischen den ursprünglichen GPX-Punkten.
- **Aufstieg und Abstieg:** Summe aller Höhenzunahmen bzw. -abnahmen zwischen aufeinanderfolgenden
  ursprünglichen GPX-Punkten, ohne Glättung und ohne Schwelle. So rechnet Bergfex offenbar: An der
  Beispieldatei ergibt das genau 123 / 127 m wie die Bergfex-Angaben; die früher vorgesehene Glättung auf
  40 m mit 3-m-Schwelle ergab nur 101 / 107 m. Bergfex speichert bereits geglättete Höhen. Bei verrauschten
  Höhen anderer Quellen (z. B. reines GPS) liegt der Wert damit eher zu hoch. Geprüft nur an dieser einen Datei.
- **Höchster Punkt.**
- **Dauer:** letzte minus erste Zeit, also die Gesamtzeit mit Pausen wie `TotalElapsedTime` (an der
  Beispieldatei identisch: 9896 s). Ohne Zeitangaben gibt es keine Dauer.

Für die ganze Tour: Strecke, Aufstieg und Abstieg zusammengezählt, höchster Punkt ist das Maximum, Dauer ist
die Summe der Etappen (Nächte zählen nicht). Das gilt für beide Quellen.

Höhenprofil, Höhe am Cursor und Steigung kommen immer aus den Punkten der GPX-Datei. Sie können daher leicht
von den Bergfex-Kennzahlen abweichen, z. B. kann der höchste Punkt im Profil etwas anders sein.

Beispieldatei: [`widgets/wanderung/testdaten/Natz_-_Schabs_Apfelweg.gpx`](widgets/wanderung/testdaten/Natz_-_Schabs_Apfelweg.gpx) (eine Spur, ein Stück, 1202 Punkte mit Höhe und Zeit). Vergleich dort:
Strecke Bergfex 8051 m, eigene Berechnung 8042 m; höchster Punkt 901 m bzw. 901,3 m.

### 4.4 Fotos der Tour

- Zur Tour gehören genau die Fotos aus `[[wanderung.foto]]`. Beim Bauen wird kein GPS ausgewertet.
- In der Tour stehen die Fotos nach Etappe und km sortiert.
- Ein Foto darf in mehreren Wanderungen vorkommen.
- Im Album steht nur die Position auf der Route (Etappe und km), nie eine GPS-Koordinate (G3).

### 4.5 Kartenkacheln

- Der Bau lädt die Kacheln vom Server in `kacheln` der jeweiligen Wanderung, Standard OpenStreetMap. Die
  Quellenangabe `quelle` steht sichtbar auf der Karte.
- Jede Wanderung hat ihre eigene Einstellung. Das Widget hängt nicht von `[karte]` ab und funktioniert auch,
  wenn das Album keine Karte hat. Eine Einstellung für die ganze Datei gibt es bewusst nicht.
- Die fertige Seite lädt keine Kacheln nach; alle stecken in der HTML-Datei (G1).
- Je Zoomstufe werden nur die Kacheln geladen, die die Route berührt, plus ein Ring von Kacheln drumherum.
- Jede Kachel steckt nur einmal pro Wanderung in der Datei. Sie wird als JPEG mit `kachel_qualitaet`
  gespeichert.
- Zwischenspeicher und Abruf wie bei der Karte (SPEC 6.6): `~/.cache/fotoalbum/kacheln`, eigener
  User-Agent, zwei Verbindungen.
- Es gibt keine Höchstzahl von Kacheln (Entscheidung 6). Der Bau nennt je Wanderung Anzahl und Größe der
  Kacheln und wie viele davon neu geladen wurden (seit Version 1.13).
- Mit `grundkarte = false` werden keine Kacheln geladen. Die Route liegt dann auf einer leichten Fläche.

## 5. Platz auf der Seite

- Jede Wanderung ist ein eigener Abschnitt, in der Reihenfolge der `album.toml`. Die Wanderungen stehen
  zwischen Karte und Fotoraster.
- Der Abschnitt ist einklappbar wie Stationen und Karte (SPEC 6.5): am Desktop offen, am Handy zu. Der Kopf ist
  eine Pille mit dem Titel der Wanderung.
- Der Inhalt liegt in einem Passepartout über die volle Breite (Rand 28 px, am Handy 12 px).

## 6. Aufbau

### 6.1 Desktop

Von oben nach unten:

1. Tag-Schalter mit Zeile darunter (nur mehrtägig, Abschnitt 11)
2. Kennzahlen in einer Reihe, mittig
3. Karte links, Detailspalte rechts (300 px breit)
4. Höhenprofil mit Regler, volle Breite
5. „Unterwegs"-Liste

### 6.2 Handy

Alles untereinander: Tag-Schalter, Kennzahlen in zwei Reihen, Karte im Format 5:4, Höhenprofil mit Regler,
Detailkarte, „Unterwegs"-Liste.

### 6.3 Kennzahlen

- Je Kennzahl ein Wert (20 px fett, am Handy 17 px) und darunter eine Beschriftung (13 px, gedämpft).
- Reihenfolge: Datum (nur mehrtägig), Strecke, Aufstieg, Abstieg, Höchster Punkt, Dauer.
- Schreibweise: `4,7 km`, `825 m`, `2.093 m`, `2:53 h`. Fehlt ein Wert, entfällt die Kennzahl.

## 7. Karte

### 7.1 Bedienung

- Drei feste Zoomstufen. Zoomen springt von Stufe zu Stufe.
- Die Stufen sind relativ. `0` ist die größte Kartenstufe, bei der die ganze Route der Ansicht ins Bild passt,
  am Desktop wie am Handy. `2` heißt: zwei Stufen näher heran. So passen eine lange Gesamttour und eine kurze
  Etappe gleich gut.
- Jede Ansicht (Gesamt, jeder Tag) hat ihre eigene Stufe `0`. Dadurch werden mehr Kacheln gebraucht (4.5).
- Keine Stufe geht über die größte Stufe der Kachelquelle hinaus (bei OpenStreetMap 18, wie bei der Karte).
- Knöpfe: Plus, Minus, „Alles zeigen". Es sind schwebende Knöpfe (44 px) oben rechts auf der Karte.
- Maus: Ziehen verschiebt, Doppelklick zoomt hinein, Strg/⌘ + Mausrad zoomt.
- Touch: zwei Finger verschieben und zoomen. Ein Finger scrollt die Seite.
- „Alles zeigen" kehrt zur ersten Stufe zurück, mit der ganzen Route der Ansicht im Bild.
- Verschieben geht nur so weit, wie Kacheln vorhanden sind.

### 7.2 Zeichnung

- Route: Orange, 3,5 px, mit weißem Rand.
- Anfang der Route: grüner Punkt. Ende: roter Punkt. Beide mit weißem Rand.
- Foto: Marke mit Kamera-Symbol. Halt: Marke mit seinem Symbol. Marken sind 30 px groß, in „Betont", mit
  weißem Rand.
- Der ausgewählte Eintrag bekommt einen orangen Ring.
- Die Cursor-Position des Reglers ist ein orangener Punkt auf der Route.
- Im Dunkelmodus wird nur das Kartenbild abgedunkelt. Route, Punkte und Marken bleiben gleich.

### 7.3 Foto-Fenster

- Ein Klick auf eine Foto-Marke öffnet ein kleines Fenster an der Marke. Es zeigt das Foto im Passepartout.
- Es hat Knöpfe für zurück, weiter und schließen.
- Ein Klick auf das Foto öffnet die Großansicht (Abschnitt 12).

## 8. Höhenprofil und Regler

### 8.1 Profil

- Das Profil zeigt die Höhe über der Strecke. Unten steht die Strecke in km, links die Höhe in m.
- Feine Rasterlinien, die Fläche unter der Linie leicht orange.

### 8.2 Leiste mit Einträgen

- Über dem Profil steht eine Leiste mit allen Einträgen an ihrer Position.
- Desktop, einzelner Tag: Fotos als kleine Passepartouts (50 px), Halte als Marke mit Namen darunter.
- Sonst (Handy, „Gesamt"): Fotos als Punkte, Halte als Marke.
- Ein Klick auf einen Eintrag wählt ihn aus.

### 8.3 Regler

- Unter dem Profil liegt eine Schiene. Der Teil bis zum Griff ist orange.
- Jeder Eintrag ist ein kleiner Punkt auf der Schiene.
- Der Griff ist 44 px groß, weiß, mit orangem Rand.
- Ziehen am Griff bewegt den Cursor im Profil und den Punkt auf der Karte mit.
- Unter dem Regler steht: Etappe (nur in „Gesamt"), km, Höhe und Steigung in Prozent. Die Steigung kommt aus
  der geglätteten Höhe.

### 8.4 Auswahl und freier Cursor

- Ist ein Eintrag ausgewählt, steht der Griff an seiner Stelle. Einen eigenen Cursor gibt es dann nicht.
- Wer den Griff zieht, hebt die Auswahl auf. Dann ist der freie Cursor zu sehen.
- **Startzustand:** Beim Öffnen und bei jedem Wechsel der Ansicht (Gesamt, Tag) ist der erste Eintrag der
  Ansicht ausgewählt. Das ist der Start, wenn die erste Etappe ein `von` hat; sonst das erste Foto oder der
  erste Halt. In der Ansicht eines späteren Tages ist es der erste Eintrag dieses Tages. Der Griff steht an
  seiner Stelle, Ring und Detail zeigen ihn.

## 9. Detail

- Desktop: Spalte rechts neben der Karte, auf einer leichten Fläche. Handy: Karte unter dem Profil.
- Oben eine kleine Zeile: Art des Eintrags, Etappe (nur in „Gesamt"), km und Höhe. Beispiel:
  `Foto · Tag 2 · 2,0 km · 1.933 m`.
- Foto: im quadratischen Passepartout, darunter die Unterschrift. Ein Klick öffnet die Großansicht.
- Halt: großes Symbol, Titel und Text.
- Unten: zurück, Zähler `n / m`, weiter. Gezählt werden die Einträge der aktuellen Ansicht.
- Blättern wählt den Eintrag aus und bewegt Regler und Karte mit.

## 10. „Unterwegs"-Liste

- Überschrift „Unterwegs", mittig, gedämpft.
- Aufbau wie die Zeitleiste der Stationen, mit demselben gemeinsamen Baustein (STATIONEN.md 8.2): senkrechte Linie, Marke mit Symbol, darüber klein
  `km · Höhe`, darunter der Titel. Fotos zeigen rechts ein kleines Passepartout.
- Halte zeigen `Titel – Text`.
- Der ausgewählte Eintrag ist fett und hat einen orangen Ring um die Marke.
- Ein Klick auf einen Eintrag wählt ihn aus.
- Desktop, ein Tag: die Einträge in zwei Spalten. „Gesamt": je Etappe eine Spalte, nebeneinander, mit
  Überschrift `Tag n` und darunter `Datum · km`. Handy: alles untereinander.

## 11. Mehrtägige Touren

### 11.1 Tag-Schalter

- Eine Reihe von Knöpfen: `Gesamt | Tag 1 | Tag 2 | …`. Der gewählte ist gefüllt.
- Darunter eine Zeile, bei „Gesamt": `3 Tage · 28,4 km · Parkplatz → Talstation`. Bei einem Tag:
  `Titel · Datum · von → bis`.
- Bei eintägigen Touren gibt es keinen Schalter.

### 11.2 Ansicht „Gesamt"

- Die Etappen wechseln sich in drei Orangetönen ab. Jede hat eine Plakette `Tag n`.
- Fotos und einfache Halte sind auf der Karte nur kleine Punkte (10 px). Übernachtung, Gipfel und Ziel behalten
  ihr Symbol.
- Das Profil läuft durch alle Tage. Trennlinien zeigen die Tagesgrenzen. Die Tage liegen auf abwechselnd
  getönten Streifen, beschriftet mit `Tag n · km`.

### 11.3 Ansicht eines Tages

- Die gewählte Etappe ist orange. Die anderen sind gestrichelt und gedämpft.
- Profil, Kennzahlen, Detail und Liste zeigen nur diese Etappe.

### 11.4 Start, Übernachtung, Ziel

Diese Halte entstehen von selbst aus `von` und `bis`:

- `von` der ersten Etappe wird der Start (Symbol `start`).
- `bis` jeder Etappe außer der letzten wird eine Übernachtung (Symbol `bett`).
- `bis` der letzten Etappe wird das Ziel (Symbol `flagge`).
- `von` späterer Etappen erscheint nur in der Zeile unter dem Tag-Schalter.

## 12. Fotos, Raster und Großansicht

- Tour und Fotoraster sind unabhängig. Was im Raster steht, regelt `[galerie]` (SPEC 9.6). Ohne `[galerie]`
  stehen alle Fotos im Raster, auch die der Tour.
- Ein Foto nur in der Tour zeigen: in `[galerie]` weglassen.
- Unterschrift in der Tour: die vom Verweis, sonst die vom Bild.
- Aus der Tour geöffnet, blättert die Großansicht durch die Fotos der Tour in ihrer Reihenfolge.
- Jedes Foto steckt nur einmal in der Datei. Die Tour nutzt die Vorschauen aus dem Raster. Fotos, die nicht im
  Raster stehen, bekommen einen eigenen Datenblock (SPEC 9.6).

## 13. Allgemeines

### 13.1 Ohne JavaScript

Ohne JavaScript ist von der Wanderung nichts zu sehen (G2′, ARCHITEKTUR.md 4). Das Element `<album-wanderung>`
hat keinen Inhalt und nimmt keinen Platz ein. Im Album entfällt auch der Abschnittskopf (die Pille), wie bei
Stationen und Karte: Das CSS des Rumpfs blendet `<album-abschnitt>` ohne JavaScript aus (festgelegt mit dem
Anschluss, 15.6). Der Hinweis auf fehlendes JavaScript (ARCHITEKTUR.md 3.2) nennt „die Wanderung" bzw. „die
Wanderungen".

### 13.2 Hell und Dunkel

Farben, Schrift und Schatten wie im übrigen Album (DESIGN.md). Orange, Grün und Rot sind in beiden Modi gleich.
Im Dunkeln wird nur das Kartenbild abgedunkelt.

### 13.3 Abgrenzung

- Stationen (SPEC 6.4) und Wegpunkte (SPEC 6.6) bleiben eigene Dinge. Sie haben keine Verbindung zu Wanderungen
  und Halten.
- Ein Halt heißt in der Oberfläche nie „Station".
- Eine Diashow ist ein eigenes Thema und hier nicht beschrieben.

### 13.4 Grundsätze

- **G1:** Kacheln, Route und Fotos stecken in der Datei.
- **G2′:** Ohne JavaScript nichts (13.1).
- **G3:** Es werden nur Etappe und km ausgegeben, keine Foto-Koordinaten. Die Route selbst ist bewusst
  konfiguriert, wie die Wegpunkte.
- **G6:** Alle neuen Schlüssel sind optional, `[[bild]]` bekommt keine neuen. Ohne `[[wanderung]]` bleibt
  jedes Album wie bisher.
- **Dateigröße:** Kacheln machen die Datei deutlich größer. Der Bau nennt die Größe.

## 14. Entscheidungen

Alle Fragen sind entschieden. Fragen 1–8 stammen vom Nutzer, 9–15 sind beim Ausarbeiten dazugekommen.
Einzelheiten, die erst bei der Umsetzung festgelegt wurden, stehen in 15.4.

1. **Kennzahlen:** *Entschieden:* aus Bergfex, Schalter `eigene_kennzahlen` (Standard aus), siehe 4.3.
2. **Eintägige Touren:** *Entschieden:* immer mit genau einer `[[wanderung.etappe]]`. Eine Kurzform `gpx` direkt
   an `[[wanderung]]` gibt es nicht; dort ist `gpx` ein unbekannter Schlüssel und damit ein Fehler (3.2).
3. **Zoomstufen:** *Entschieden:* relativ zur Stufe, bei der die Route ganz ins Bild passt, je Ansicht. Siehe 7.1.
4. **Position eines Halts:** *Entschieden:* entweder `km` oder `lat`/`lon`, nicht beides. Siehe 3.1.
5. **Mehrere Spuren in einer GPX:** *Entschieden (geändert):* vorerst nur eine Spur. Bei mehreren Spuren
   Meldung und nur die erste verwenden. Mehrere Stücke (`trkseg`) einer Spur werden aneinandergehängt,
   Lücken auf der Karte nicht verbunden. Siehe 4.1.
6. **Höchstzahl Kacheln:** *Entschieden:* vorerst keine Höchstzahl. `init` schätzt Anzahl und Größe (3.3), der
   Bau nennt die genauen Werte (4.5).
7. **Datum einer Etappe:** *Entschieden:* `init` schreibt es aus der GPX-Zeit, sonst aus dem ersten Foto mit
   Kommentar. Der Bau holt nichts nach. Siehe 3.3.
8. **Symbole:** *Entschieden:* feste Liste im Programm (`widgets/gemeinsam/symbole.js`). Alle Symbole der Liste sind erlaubt, auch `kamera`.
   Eigene Symbole über die `album.toml` (z. B. als SVG) gibt es nicht. Ein unbekannter Name ist ein Fehler, der
   die verfügbaren Namen nennt. Neue Symbole kommen per Änderung am Programm dazu.
9. **Symbol des Starts und Standard-Symbol eines Halts:** *Entschieden:* Der Start bekommt ein neues Symbol
   `start`, einen Kreis mit Punkt in der Mitte. Ein Halt ohne `symbol` bekommt `punkt`, wie eine Station.
10. **Gemeinsame Symbol-Tabelle:** *Entschieden:* Halte und Stationen nutzen dieselbe Tabelle mit
    `punkt`, `start`, `haus`, `tasse`, `berg`, `bett`, `flagge`, `kamera`. Stationen bekommen damit die neuen Symbole
    dazu; ihr Standard bleibt `punkt` (G6). Die Tabelle steht an einer einzigen Stelle,
    `widgets/gemeinsam/symbole.js` (`window.AlbumSymbole`); `fotoalbum.py` liest dieselbe Datei (`symbole()`).
    Das JSON eines Widgets nennt nur den Namen.
11. **Startzustand:** *Entschieden:* der erste Eintrag der Ansicht ist ausgewählt, meist der Start. Siehe 8.4.
12. **Kachelquelle:** *Entschieden:* je Wanderung eigene Schlüssel `kacheln` und `quelle`, unabhängig von
    `[karte]`. Siehe 4.5.
13. **Name aus der GPX:** *Entschieden:* `init` schlägt ihn als Titel der Wanderung vor, sonst den Dateinamen.
    Der Bau liest ihn nicht aus der GPX-Datei, sondern nimmt `titel` aus der `album.toml`. Siehe 3.3.
14. **GPX-Dateien zu Wanderungen zusammenfassen:** *Entschieden*, siehe Abschnitt 3.4.

15. **Felder der Bergfex-Angaben:** *Entschieden* an der Beispieldatei `widgets/wanderung/testdaten/Natz_-_Schabs_Apfelweg.gpx`: Zuordnung
    in 4.3, Dauer ist die Gesamtzeit mit Pausen (`TotalElapsedTime`). Die eigene Berechnung von Auf- und
    Abstieg folgt Bergfex (4.3).

**Für später vorgemerkt:** Andere Wege, an die Kacheln zu kommen, als jede einzeln vom OpenStreetMap-Server
zu laden. Grund: Dateigröße und die Nutzungsregeln von OpenStreetMap, die massenhaftes Herunterladen
verbieten. Dazu gehört auch die Möglichkeit, die Kacheln in einem Verzeichnis neben der HTML-Datei abzulegen
statt sie einzubetten (vgl. SPEC 9.1). Noch nicht beauftragt.

SPEC 9.2 („Route aus GPX-Datei") ist mit der Umsetzung dieses Widgets erledigt (Entscheidung des Nutzers).

## 15. Umsetzung

### 15.1 Aufbereitung in `fotoalbum.py`

Abschnitt „Wanderung" vor `cmd_build`. Einstieg ist `wanderung_daten(w, basis, fotos, kachel_nr,
zwischenspeicher)`, aufgerufen von `cmd_build` (15.6) und der Testseite:

- `w` ist ein `[[wanderung]]`-Block, wie `tomllib` ihn liefert; geprüft wird nach 3.2.
- `fotos` bildet jeden `datei`-Wert aus `[[bild]]` auf `vorschau` und `gross` (ids der eingebetteten Bilder),
  `breite`, `hoehe`, `unterschrift` und `panorama` ab, freiwillig auf `datum` (ISO-Text) und `name` (Dateiname für
  „Speichern"). Die Bilder bettet der Aufrufer ein.
- Rückgabe: der Ausschnitt für den JSON-Block (15.2) und die Kacheln als Liste `(id, Base64)` für
  `<script>`-Blöcke. Die ids heißen `kachel-N`, ab `kachel_nr`.
- `zwischenspeicher=False` lädt Kacheln ohne den Zwischenspeicher (Testseite mit lokalem Kachelserver).

Hilfsfunktionen: `gpx_lesen` (4.1), `etappe_aufbereiten` (4.2, 4.3), `steigungen`, `naechster_routenpunkt` (3.1),
`wanderung_zoom`, `route_kacheln`, `wanderung_ansichten` (Ansichten, Zoomstufen und benötigte Kacheln; auch für die
Schätzung in `init`), `kacheln_jpeg` (4.5). Konstanten: `WANDERUNG_DEFAULTS`, `HALT_ABSTAND_M`,
`ROUTE_PUNKTE`, `ROUTE_MIN_ABSTAND_M`, `STEIGUNG_FENSTER_M`, `KM_TOLERANZ_M`,
`WANDERUNG_MAX_ZOOM`, `WANDERUNG_WELT_Z`, `WANDERUNG_KARTE`, `WANDERUNG_KARTE_RAND`; für `init` `FOTO_ABSTAND_M`,
`ETAPPEN_ABSTAND_M` und `KACHEL_SCHAETZUNG_BYTES`.

### 15.2 Datenformat

Der Ausschnitt im JSON-Block `album-daten` (ARCHITEKTUR.md 3.5). Strecken in Metern, Dauer in Sekunden, Datum
als ISO-Text; Koordinaten der Route als Web-Mercator-Pixel bei Zoomstufe `welt_z` (ganzzahlig).

```json
{"version": 1, "titel": "…", "grundkarte": true, "quelle": "© …", "welt_z": 18,
 "kennzahlen": {"strecke": 20620, "aufstieg": 1714, "abstieg": 2120, "hoechster": 2383, "dauer": 23050},
 "etappen": [{"titel": "Tag 1", "datum": "2026-08-04", "von": "Parkplatz", "bis": "Berghütte", "laenge": 7497,
              "kennzahlen": {…}, "x": […], "y": […], "m": […], "h": […], "s": […], "luecken": [314]}],
 "eintraege": [{"art": "halt", "etappe": 0, "m": 0, "titel": "Parkplatz", "symbol": "start"},
               {"art": "foto", "etappe": 0, "m": 900, "vorschau": "vorschau-1", "gross": "voll-1",
                "breite": 1200, "hoehe": 800, "unterschrift": "…", "datum": "2026-08-04", "name": "IMG_1234.jpg"}],
 "ansichten": [{"etappen": [0, 1, 2], "stufen": {"desktop": [12, 14, 15], "handy": [10, 12, 13]}}, …],
 "kacheln": [[14, 8723, 5712, "kachel-1"], …]}
```

- `kennzahlen` der Tour und je Etappe: fehlende Werte fehlen (4.3, 6.3).
- `etappen[].x/y/m/h/s`: vereinfachte Route (4.2); `m` Meter ab Etappenbeginn, `h` Höhe, `s` Steigung in
  Prozent. `h` und `s` fehlen, wenn die GPX-Datei keine Höhen hat. `luecken`: Indizes, an denen ein neues Stück
  beginnt (4.1).
- `eintraege`: nach Etappe und Meter sortiert. `etappe` zählt ab 0. Start, Übernachtung und Ziel (11.4) sind
  gewöhnliche Halte. `datum` und `name` an Fotos sind freiwillig (seit Version 1.12); das Album setzt sie wie im
  Raster (`datum` nur mit `bilddatum_anzeigen`).
- `ansichten`: bei mehrtägigen Touren zuerst „Gesamt", dann je Tag. `stufen` sind die absoluten Zoomstufen je
  Gerät (7.1).
- `kacheln`: `[z, x, y, id]`.
- `symbol` an Halten ist nur der Name. Die Zeichnung nimmt die Component aus `symbole.js` (Entscheidung 10);
  Fotos bekommen dort das Symbol `kamera`. Ein unbekannter Name wird als Punkt gezeichnet.

### 15.3 Schnittstelle der Component

| | |
|---|---|
| Datei | `widgets/wanderung/wanderung.js`, braucht aus `widgets/gemeinsam/` `einbettung.js`, `symbole.js`, `zeichnen.js`, `zeitleiste.js` (STATIONEN.md 8) und `format.js` (KARTE.md 8.1) |
| Element | `<album-wanderung>` |
| Eingabe | Eigenschaft `daten` (15.2); im Album gesetzt aus `album-daten`, Schlüssel im Attribut `data-daten` |
| Inhalt | keiner (13.1) |
| Bilddaten | `vorschau`, `gross` und die Kacheln sind `id`s von `<script>`- oder `<img>`-Elementen der Seite |
| Farben | `--fg`, `--muted`, `--mat`, `--mat-shadow`, `--btn-bg`, `--btn-fg`, `--nav-bg`, `--nav-shadow`, `--linie`; `--karte-filter` dunkelt das Kartenbild ab (im Album dunkel gesetzt) |
| Schrift | `--album-schrift`, Standard: die Schrift der Umgebung |
| Ereignisse | `album-grossansicht` (`bubbles`, `composed`), `detail = {bilder: [{bild, vorschau, unterschrift, datum, name, breite, hoehe}], start}`: alle Fotos der Tour in ihrer Reihenfolge, `start` ist das angeklickte; `datum` und `name` nur, wo bekannt |
| Zustand | Attribut `aktiv`, sobald das Widget läuft |

Das Passepartout (5) gehört zur Component (`:host`), damit sie auch auf fremden Seiten wie im Album aussieht.

### 15.4 Bei der Umsetzung festgelegt

1. **Stufe 0 je Gerät:** Handy und Desktop haben je eine eigene Stufe 0, berechnet für eine angenommene Größe
   der Karte (`WANDERUNG_KARTE`: Desktop 740 × 555 px, Handy 334 × 267 px). Ist die Karte im Browser kleiner,
   wird Stufe 0 so weit verkleinert, dass die Route ins Bild passt.
2. **Kacheln auf Stufe 0:** außer den Kacheln an der Route (plus Ring) alle, die bei „Alles zeigen" im Bild
   sind. Verschieben geht bis zum Rand der Kacheln dieser Zoomstufe.
3. **Zwei Finger** zoomen stufenlos; beim Loslassen rastet die Karte auf der nächsten Stufe ein. Ein Finger
   scrollt die Seite (`touch-action: pan-x pan-y`).
4. **Ohne Höhen** entfallen Profilfläche, Höhe und Steigung; Leiste, Achse und Regler bleiben.
5. **Detail beim freien Cursor:** zeigt weiter den zuletzt gewählten Eintrag, der Zähler zeigt `– / m`.
   Zurück und Weiter wählen dann den Eintrag vor bzw. nach dem Cursor.
6. **Leiste über dem Profil:** Einträge, die sich überdecken würden, rücken in eine zweite oder dritte Reihe.
7. **Klick ins Profil** setzt den freien Cursor wie der Regler. Am Handy lässt sich nur der Griff ziehen,
   damit man über der Schiene scrollen kann.
8. **Datum** im Zeitraum wie SPEC 4 (`4. – 6. August 2026`, mit Leerzeichen); der Entwurf schreibt `4.–6.`.
9. **Fotos in der Leiste am Handy** als Punkte, wie 8.2 sagt; der Entwurf zeigt dort kleine Kamera-Marken.
10. **Großansicht:** Ereignis `album-grossansicht` (15.3) mit `bild`, `vorschau`, `unterschrift`, `breite` und
    `hoehe` (GRUNDANSICHT 7.1). Die Testseite benutzt seit Version 1.11 die Component `<album-grossansicht>`.
11. **Bergfex-Hinweis:** Fehlen Bergfex-Angaben, nennt die Aufbereitung die Etappen, deren Kennzahlen selbst
    berechnet wurden; fehlen nur einzelne Werte, auch deren Namen.
12. **Start im verborgenen Zustand** (z. B. im zugeklappten Abschnitt am Handy): Solange die Karte keine Größe
    hat, berechnet das Widget nichts. „Alles zeigen" wird nachgeholt, sobald sie sichtbar wird.
13. **Etappe ohne Strecke** (ein Punkt oder alle Punkte an derselben Stelle) ist ein Fehler beim Aufbereiten.
14. **Profil je Ansicht:** Es erscheint, wenn alle Etappen der Ansicht Höhen haben. Fehlen einer Etappe die
    Höhen, gibt es in „Gesamt" kein Profil, an den übrigen Tagen schon.

### 15.5 Ungeprüft

- Geprüft nur in Chrome (Playwright), Desktop- und Handybreite, hell und dunkel, ohne JavaScript; Zwei-Finger-
  Zoom nur mit nachgestellten Touch-Ereignissen.
- Nicht geprüft: echte Handys, Safari, Firefox, echte OpenStreetMap-Kacheln, sehr lange Touren (Anzahl der
  Kacheln, Dateigröße).

### 15.6 Anschluss an die `album.toml` (Version 1.12)

- **Bau (`cmd_build`):** liest `[[wanderung]]` (eine einfache Tabelle `[wanderung]` ist ein Fehler) und ruft
  `wanderung_daten` je Wanderung auf, **bevor** die Bilder verarbeitet werden, damit Fehler in der Konfiguration
  sofort auffallen; Breite und Höhe der Fotos trägt der Bau danach ein. Die Kacheln stehen als `<script>`-Blöcke
  `kachel-N` am Ende des `<body>`, fortlaufend über alle Wanderungen, und werden einzeln in die Datei geschrieben.
- **Platz:** je Wanderung `<album-abschnitt titel="…"><album-wanderung data-daten="wanderung-n">` nach der Karte
  (Platzhalter `%%WANDERUNGEN%%`), Schlüssel im JSON-Block `wanderung-1`, `wanderung-2`, … in der Reihenfolge der
  `album.toml`. Ohne JavaScript entfällt auch die Pille (13.1).
- **Fotos (12, GRUNDANSICHT 4):** Ein Foto der Galerie verweist auf `vorschau-k` (das `<img>` im Raster) und `voll-k`
  (das große Bild der Großansicht ohne JavaScript). Fotos, die nur in einer Tour stehen, bekommen die Bildnummern
  nach der Galerie, in Dateireihenfolge, und zwei `<script>`-Blöcke `vorschau-k` (1280er) und `voll-k`. Jedes Foto
  wird einmal verarbeitet und eingebettet, auch wenn es in mehreren Wanderungen vorkommt. Der Hinweis auf nicht
  eingebettete Bilder nennt nur noch Bilder, die weder in `[galerie]` noch in einer Wanderung stehen.
- **`AlbumEinbettung.bildUrl`** liefert für ein `<img>` mit `srcset` die größte Quelle: Die Vorschauen im Raster
  laden erst beim Scrollen (`loading="lazy"`) und haben vorher keine `currentSrc`; die Tour zeigt sie außerdem
  größer als das Raster.
- **Großansicht:** Das Ereignis aus der Tour trägt zusätzlich `datum` und `name` wie im Raster (GRUNDANSICHT 7.1).
- **`init` (`wanderungen_vorschlagen`):** fasst die GPX-Dateien nach 3.4 zusammen, ordnet Fotos zu und schreibt
  Blöcke, Kommentare und die Kachel-Schätzung nach 3.3. Die Einstellungen einer Wanderung stehen auskommentiert mit
  ihrem Standard da. Eine GPX-Datei, die sich nicht lesen lässt oder keine Strecke hat, übergeht `init` mit Hinweis.
  Ohne GPX-Dateien steht nur ein kurzer Kommentar in der Datei.
- **Geprüft** in Chrome (Playwright) mit synthetischen Touren und Testfotos, lokalem Kachelserver: Desktop und
  Handy, hell und dunkel, ohne JavaScript, Großansicht aus der Tour, Album ohne `[[wanderung]]` bis auf die
  eingebetteten Skripte unverändert. Nicht geprüft: echte Touren und Handyfotos, echte OpenStreetMap-Kacheln,
  lange Touren, Safari, Firefox, echte Geräte.

## 16. Prüfen

Zusätzlich zu den Prüfungen in AGENTS.md:

- Prüfskript: `python widgets/wanderung/pruefen.py` (mit `--ohne-browser` nur der Python-Teil).
  - Python: Kennzahlen der Bergfex-Tour (4.3), GPX-Sonderfälle (4.1), Halt per `lat`/`lon`, alle Fehlerfälle
    aus 3.2 und eine Etappe ohne Strecke.
  - `init` und Bau (15.6) gegen den lokalen Kachelserver: Zusammenfassen (Dreitagestour, Runde ohne Zeit, zwei
    Rundtouren an aufeinanderfolgenden Tagen bleiben getrennt), Fotos bis 200 m, km, Datum aus einem Foto,
    Kachel-Schätzung; im gebauten Album Platz des Abschnitts, `id`s der Tour-Fotos, Foto außerhalb von
    `[galerie]` genau einmal eingebettet, Kacheln, Hinweis ohne JavaScript, mehrere Wanderungen, Album ohne
    Wanderung, Fehler im Bau.
  - Browser (wenn `node` mit Playwright da ist, sonst übersprungen): Start in einem verborgenen Abschnitt,
    Etappe ohne Strecke, mehrere Mausrad-Ereignisse, Klick auf die Karte schließt das Foto-Fenster, Profil bei
    einer Etappe ohne Höhen. Das sind Fälle, die früher Fehler hatten (Review von PR #5). Im gebauten Album:
    Vorschau aus dem Raster in der Tour, bevor das Rasterbild geladen ist; Großansicht aus der Tour mit Datum und
    Name.
  - Endet mit Exit-Code 1, wenn eine Prüfung fehlschlägt. Nach jeder Änderung an Aufbereitung oder Widget
    laufen lassen.
  - Der Workflow „Testseiten" führt bei jedem Push `pruefen.py --ohne-browser` aus, nach dem Veröffentlichen
    der Testseiten. Den Browser-Teil gibt es dort nicht (kein Playwright auf dem Runner).
- Testseite: `python widgets/wanderung/testseite.py <ordner>` oder auf GitHub Pages unter
  `<branch>/wanderung/`, dazu ein Beispielalbum (mit `init` und `build` erzeugt, ein Foto nur in der Tour).
  Testfälle:

  | Fall | prüft |
  |---|---|
  | `bergfex` | echte Bergfex-Tour, Kennzahlen aus den Bergfex-Angaben, Halt per `lat`/`lon`, Start und Ziel |
  | `mehrtaegig` | erfundene Dreitagestour: „Gesamt" und Tage, Übernachtungen, Gipfel per `lat`/`lon` |
  | `ohne-hoehe-zeit` | keine Höhen und Zeiten, `eigene_kennzahlen`, andere `zoom_stufen` |
  | `zwei-stuecke` | Lücke auf der Karte, km und Profil laufen weiter |
  | `nur-rte` | nur Route, ohne Zeit, Name aus `metadata`, `grundkarte = false` |
  | `zwei-spuren` | Hinweis, nur die erste Spur |

- Die Kacheln liefert ein lokaler Kachelserver aus `testdaten/erzeugen.py`: eine erfundene Landschaft in
  Höhenstufen mit Höhenlinien und der Aufschrift `z/x/y`. Die Höhenlinien laufen über Kachelgrenzen und
  Zoomstufen hinweg; versetzte Kacheln oder eine falsch liegende Route fallen dort auf. Die Höhen der
  synthetischen GPX-Dateien stammen aus derselben Landschaft.
- Testdaten: die echte Bergfex-GPX-Datei `widgets/wanderung/testdaten/Natz_-_Schabs_Apfelweg.gpx`; künstliche GPX-Dateien mit und ohne Höhe und Zeit, eine mit zwei Spuren (Meldung, nur die erste wird verwendet), eine mit zwei Stücken, eine nur mit `rte`.
  Fotos mit GPS nahe der Route und weit weg (`erzeugen.foto` mit `gps` und `zeit`, für `init`).
- Kacheln von einem lokalen Testserver (per `kacheln` an der Wanderung), nicht von OpenStreetMap (Testseite).
- Eintägig und mehrtägig, jeweils Desktop und Handy, hell und dunkel, und ohne JavaScript.
- Regler, Blättern, Tag-Schalter, Zoom per Knopf, Mausrad und zwei Fingern, Foto-Fenster, Großansicht aus der
  Tour.
- `init` mit GPX-Dateien und Fotos mit GPS: Blöcke, Etappen und km stimmen; Fotos weiter als 200 m weg
  fehlen.
- `[galerie]` ohne ein Tour-Foto: Foto fehlt im Raster, ist in der Tour da und nur einmal in der Datei.
