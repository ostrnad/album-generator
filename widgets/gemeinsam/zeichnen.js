/* ── Zeichnen: kleine Hilfen für Text und Symbole, gemeinsam für alle Components (STATIONEN.md 8.1) ──
   Muss vor den Components geladen werden, die es benutzen; auf fremden Seiten mit einbinden.
   Symbole kommen aus der gemeinsamen Tabelle window.AlbumSymbole (symbole.js). */
(function(){
"use strict";
if(window.AlbumZeichnen)return;

/* Text für HTML maskieren */
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}

/* Symbol-SVG 24×24 als Strichzeichnung in currentColor (DESIGN.md 5) */
function svg(inhalt,gr,strich){return '<svg aria-hidden="true" width="'+gr+'" height="'+gr+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="'+(strich||2)+'" stroke-linecap="round" stroke-linejoin="round">'+inhalt+"</svg>"}

/* SVG eines Symbols aus der Tabelle; null bei "punkt", unbekanntem Namen oder fehlender Tabelle */
function symbol(name,gr,strich){var s=window.AlbumSymbole&&window.AlbumSymbole[name];return s?svg(s,gr,strich):null}

window.AlbumZeichnen={esc:esc,svg:svg,symbol:symbol};
})();
