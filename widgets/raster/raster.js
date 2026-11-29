/* ── <album-raster>: das Fotoraster der Grundansicht öffnet die Großansicht ──
   Beschreibung: RASTER.md, gemeinsame Grundlage: GRUNDANSICHT.md.

   Eingabe:  keine Eigenschaft. Inhalt ist das HTML der Grundansicht, das der Bau schreibt:
             <main class="raster"> mit <figure class="foto" id="foto-k" data-w data-h [data-datum] data-name>,
             darin <a class="mat" href="#gross-k"><img id="vorschau-k" …></a> und optional <figcaption>.
             Panoramen (<figure class="pano">) fasst das Raster nicht an.
   Aussehen: kein Shadow DOM, keine eigenen Regeln; es gilt das CSS der Seite (RASTER.md 7.1).
   Ereignisse: Klick auf ein Foto löst "album-grossansicht" am Link aus (bubbles, composed),
             detail = {bilder: [{bild, vorschau, unterschrift?, datum?, name, breite, hoehe}], start}.
   Zustand:  Attribut aktiv, sobald das Widget läuft. */
(function(){
"use strict";
if(!window.customElements||customElements.get("album-raster"))return;

/* Ein Foto der Grundansicht als Eintrag für das Ereignis (GRUNDANSICHT 7.1) */
function eintrag(f){
  var k=f.id.replace(/^foto-/,""),e={bild:"voll-"+k,vorschau:"vorschau-"+k};
  var cap=f.querySelector("figcaption");
  if(cap&&cap.textContent)e.unterschrift=cap.textContent;
  if(f.hasAttribute("data-datum"))e.datum=f.getAttribute("data-datum");
  if(f.hasAttribute("data-name"))e.name=f.getAttribute("data-name");
  var w=+f.getAttribute("data-w"),h=+f.getAttribute("data-h");
  if(w>0&&h>0){e.breite=w;e.hoehe=h}
  return e;
}

class AlbumRaster extends HTMLElement{
  connectedCallback(){
    if(this._an)return;
    this._an=true;
    var el=this;
    /* Ereignisdelegation: die Fotos werden erst beim Klick gesammelt */
    this.addEventListener("click",function(ev){
      var a=ev.target.closest&&ev.target.closest("a.mat"),f=a&&a.closest("figure.foto");
      if(!f||!el.contains(f))return;
      ev.preventDefault();
      var figs=[].slice.call(el.querySelectorAll("figure.foto[id^='foto-']"));
      var start=figs.indexOf(f);if(start<0)return;
      a.dispatchEvent(new CustomEvent("album-grossansicht",{bubbles:true,composed:true,
        detail:{bilder:figs.map(eintrag),start:start}}));
    });
    /* Mittelklick öffnete einen neuen Tab mit #gross-k, der mit JavaScript nichts zeigt */
    this.addEventListener("auxclick",function(ev){
      if(ev.button===1&&ev.target.closest&&ev.target.closest("figure.foto a.mat"))ev.preventDefault();
    });
    this.setAttribute("aktiv","");
  }
}
customElements.define("album-raster",AlbumRaster);
})();
