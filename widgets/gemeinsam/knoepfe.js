/* ── Knöpfe: Knopfarten und Bedienungssymbole aus DESIGN.md 5 für das Shadow DOM einer Component ──
   Beschreibung: GROSSANSICHT.md 8.2. Gemeinsam für Components mit Knöpfen; bisher benutzt von der Großansicht.
   Braucht zeichnen.js (AlbumZeichnen.svg), das zum Zeitpunkt des Aufrufs von symbol() geladen sein muss.

   AlbumKnoepfe.CSS     Regeln für <button> im Shadow DOM:
                          .k-rund       runder Knopf, 44 × 44 px, durchsichtig, Rand --k-rand (Standard --muted)
                          .k-betont     betonter Knopf, 44 px hoch, --btn-bg/--btn-fg, Symbol und Wort, 15 px
                          .k-schwebend  schwebender Knopf, --k-groesse (Standard 44 px), --nav-bg/--nav-shadow
                        dazu [disabled] (35 % deckend) und der Fokusrahmen.
   AlbumKnoepfe.symbol(name, groesse, klasse)
                        SVG eines Bedienungssymbols: zurueck, weiter, zu, speichern, mond, sonne; null, wenn
                        unbekannt. Ohne groesse: 20 px beim Blättern, sonst 18 px (DESIGN.md 5). */
(function(){
"use strict";
if(window.AlbumKnoepfe)return;

var PFADE={
  zurueck:'<path d="M15 5l-7 7 7 7"/>',
  weiter:'<path d="M9 5l7 7-7 7"/>',
  zu:'<path d="M6 6l12 12M18 6L6 18"/>',
  speichern:'<path d="M12 4v12M7 11l5 5 5-5M5 20h14"/>',
  mond:'<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
  sonne:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'
};

function symbol(name,gr,klasse){
  var p=PFADE[name];if(!p||!window.AlbumZeichnen)return null;
  var s=AlbumZeichnen.svg(p,gr||(name==="zurueck"||name==="weiter"?20:18));
  return klasse?s.replace("<svg ",'<svg class="'+klasse+'" '):s;
}

var CSS=
"button{font:inherit;color:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}"+
"button:focus-visible{outline:2px solid var(--fg,#1F2A24);outline-offset:3px}"+
".k-rund{width:44px;height:44px;flex:none;display:flex;align-items:center;justify-content:center;background:transparent;border:1px solid var(--k-rand,var(--muted,#4A584F));border-radius:999px;padding:0}"+
".k-betont{height:44px;padding:0 18px;display:flex;align-items:center;gap:8px;background:var(--btn-bg,#1F2A24);color:var(--btn-fg,#fff);border:none;border-radius:999px;font-size:15px}"+
".k-schwebend{width:var(--k-groesse,44px);height:var(--k-groesse,44px);display:flex;align-items:center;justify-content:center;background:var(--nav-bg,#fff);box-shadow:var(--nav-shadow,0 1px 2px rgba(31,42,36,.16));border:none;border-radius:999px;padding:0}"+
".k-rund[disabled],.k-betont[disabled],.k-schwebend[disabled]{opacity:.35;cursor:default}";

window.AlbumKnoepfe={CSS:CSS,symbol:symbol};
})();
