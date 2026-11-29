/* ── <album-stationen>: Stationen als senkrechte Zeitleiste ──
   Beschreibung: STATIONEN.md, Architektur: ARCHITEKTUR.md.

   Eingabe:  element.daten = {version: 1, eintraege: [{name, text, symbol}]} (STATIONEN.md 4.1, erzeugt von
             fotoalbum.py, stationen_daten). Symbole kommen nur als Name; unbekannte werden als Punkt gezeichnet.
   Braucht:  symbole.js, zeichnen.js und zeitleiste.js aus widgets/gemeinsam/, vorher geladen.
   Inhalt:   keiner; ohne JavaScript ist nichts zu sehen (G2′, STATIONEN.md 10.1).
   Aussehen: Farben über --fg, --muted, --bg, --btn-bg, --btn-fg, --linie; --zl-grund ist der Ring um die Marken
             (Standard --bg, am Element überschreibbar); Schrift über --album-schrift.
   Ereignisse: keine. Zustand: Attribut "aktiv", sobald das Widget läuft. */
(function(){
"use strict";
if(!window.customElements||customElements.get("album-stationen"))return;
if(!window.AlbumZeichnen||!window.AlbumZeitleiste){if(window.console)console.error("album-stationen braucht zeichnen.js und zeitleiste.js");return}

var CSS=AlbumZeitleiste.CSS+
":host{display:block;color:var(--fg,#1F2A24);font-family:var(--album-schrift,inherit);font-size:16px;line-height:1.35;--zl-grund:var(--bg,#DCE3DD)}"+
":host(:not([aktiv])){display:none}"+
".zl{max-width:720px;margin:0 auto}"+
".zl>li:last-child{padding-bottom:0}"+
"@media (max-width:700px){:host{--zl-einzug:40px;--zl-abstand:16px;--zl-schrift:15px}}";

class AlbumStationen extends HTMLElement{
  constructor(){
    super();
    this._daten=null;
    this.attachShadow({mode:"open"}).innerHTML="<style>"+CSS+'</style><ol class="zl"></ol>';
  }
  get daten(){return this._daten}
  set daten(d){this._daten=d;this._zeichnen()}
  connectedCallback(){
    /* daten wurde gesetzt, bevor das Element definiert war: als Eigenschaft des Objekts übernehmen */
    if(Object.prototype.hasOwnProperty.call(this,"daten")){var d=this.daten;delete this.daten;this.daten=d}
  }
  _zeichnen(){
    var ol=this.shadowRoot.querySelector("ol"),e=(this._daten&&this._daten.eintraege)||[];
    ol.innerHTML="";
    e.forEach(function(st){
      ol.appendChild(AlbumZeitleiste.eintrag({symbol:st.symbol||"punkt",punkt:"klein",oben:st.name,text:st.text}));
    });
    if(e.length)this.setAttribute("aktiv","");else this.removeAttribute("aktiv");
  }
}

customElements.define("album-stationen",AlbumStationen);
})();
