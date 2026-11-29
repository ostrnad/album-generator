/* ── <album-abschnitt>: einklappbarer Abschnitt mit einer Pille als Kopf (STATIONEN.md 7) ──
   Gemeinsamer Teil für Abschnitte der Seite, deren Inhalt eine Component ist (Stationen, später Karte und
   Wanderungen). Braucht keine weiteren Dateien.

   Eingabe:  Attribut "titel" = Text der Pille; Inhalt (Slot) = das Widget-Element.
   Verhalten: am Desktop offen, am Handy (bis 700 px) zu. Bis zum ersten Klick folgt der Zustand der
             Fensterbreite, danach bleibt die Wahl. Der Zustand wird nicht gemerkt.
   Zustand:  Attribut "offen" (lesen und setzen; von außen gesetzt gilt es wie ein Klick), "aktiv", sobald es läuft.
   Aussehen: Farbe über --muted; Schrift über --album-schrift. Ereignisse: keine.
   Ohne JavaScript blendet das CSS des Albums das unbekannte Element samt Inhalt aus (album-abschnitt:not(:defined)). */
(function(){
"use strict";
if(!window.customElements||customElements.get("album-abschnitt"))return;

var PFEIL='<svg aria-hidden="true" class="pfeil" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>';
var CSS=
":host{display:flex;flex-direction:column;align-items:center;gap:28px;font-family:var(--album-schrift,inherit)}"+
".kopf{height:44px;padding:0 14px 0 18px;display:inline-flex;align-items:center;gap:8px;font:inherit;font-size:15px;line-height:1.35;color:var(--muted,#4A584F);"+
  "background:transparent;border:1px solid var(--muted,#4A584F);border-radius:999px;cursor:pointer;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent}"+
".kopf:focus-visible{outline:2px solid var(--fg,#1F2A24);outline-offset:3px}"+
".pfeil{transition:transform .2s}"+
":host([offen]) .pfeil{transform:rotate(180deg)}"+
".inhalt{width:100%}"+
":host(:not([offen])) .inhalt{display:none}"+
"@media (max-width:700px){:host{gap:20px}.kopf{font-size:14px}}";

class AlbumAbschnitt extends HTMLElement{
  static get observedAttributes(){return ["titel","offen"]}
  constructor(){
    super();
    this._geklickt=false;this._selbst=false;
    this.attachShadow({mode:"open"}).innerHTML="<style>"+CSS+'</style><button type="button" class="kopf" aria-expanded="false"><span></span>'+PFEIL+
      '</button><div class="inhalt"><slot></slot></div>';
    var el=this;
    this._mq=window.matchMedia("(max-width:700px)");
    this._mqWechsel=function(){if(!el._geklickt)el._setzen(!el._mq.matches)};
    this.shadowRoot.querySelector(".kopf").addEventListener("click",function(){el._geklickt=true;el._setzen(!el.hasAttribute("offen"))});
  }
  connectedCallback(){
    this.shadowRoot.querySelector("span").textContent=this.getAttribute("titel")||"";
    if(!this._geklickt)this._setzen(!this._mq.matches);
    if(this._mq.addEventListener)this._mq.addEventListener("change",this._mqWechsel);else if(this._mq.addListener)this._mq.addListener(this._mqWechsel);
    this.setAttribute("aktiv","");
  }
  disconnectedCallback(){
    if(this._mq.removeEventListener)this._mq.removeEventListener("change",this._mqWechsel);else if(this._mq.removeListener)this._mq.removeListener(this._mqWechsel);
  }
  attributeChangedCallback(name){
    if(name==="titel")this.shadowRoot.querySelector("span").textContent=this.getAttribute("titel")||"";
    else{
      if(!this._selbst)this._geklickt=true; /* von außen gesetzt: gilt wie ein Klick */
      this.shadowRoot.querySelector(".kopf").setAttribute("aria-expanded",this.hasAttribute("offen")?"true":"false");
    }
  }
  get offen(){return this.hasAttribute("offen")}
  set offen(v){this.toggleAttribute("offen",!!v)}
  _setzen(offen){
    if(offen===this.hasAttribute("offen"))return;
    this._selbst=true;this.toggleAttribute("offen",offen);this._selbst=false;
  }
}

customElements.define("album-abschnitt",AlbumAbschnitt);
})();
