/* ── Symbole: gemeinsame Tabelle für Stationen und Halte der Wanderung (WANDERUNG.md Entscheidung 10) ──
   Name -> Inhalt eines 24×24-SVG (Strichzeichnung, Strich in currentColor); null = einfacher Punkt.
   Diese Datei ist die einzige Stelle, an der die Symbole stehen:
   - Web Components zeichnen damit (window.AlbumSymbole); auf fremden Seiten mit einbinden.
   - fotoalbum.py liest sie für die Prüfung der Namen und die Stationen. Deshalb steht zwischen den
     geschweiften Klammern strenges JSON: doppelte Anführungszeichen, kein Komma nach dem letzten Eintrag,
     keine Kommentare.
   Neues Symbol = neue Zeile hier; der Name ist dann als  symbol = "…"  in [[station]] und an Halten erlaubt. */
window.AlbumSymbole = {
  "punkt": null,
  "start": "<circle cx=\"12\" cy=\"12\" r=\"8\"/><circle cx=\"12\" cy=\"12\" r=\"2.5\" fill=\"currentColor\"/>",
  "haus": "<path d=\"M4 11l8-7 8 7\"/><path d=\"M6 10v10h12V10\"/>",
  "tasse": "<path d=\"M5 9h11v5a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4z\"/><path d=\"M16 10h2a2 2 0 0 1 0 4h-2\"/><path d=\"M8 4v2M12 4v2\"/>",
  "berg": "<path d=\"M3 19l6-10 4 6 3-4 5 8z\"/>",
  "bett": "<path d=\"M3 6v13\"/><path d=\"M3 15h18v4\"/><path d=\"M21 15v-3a3 3 0 0 0-3-3h-7v6\"/><circle cx=\"7\" cy=\"11\" r=\"1.6\"/>",
  "flagge": "<path d=\"M5 21V4\"/><path d=\"M5 5h12l-2.5 4 2.5 4H5\"/>",
  "kamera": "<path d=\"M4 8h3l2-2h6l2 2h3v11H4z\"/><circle cx=\"12\" cy=\"13\" r=\"3.5\"/>"
};
