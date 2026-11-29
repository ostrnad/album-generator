/* ── <album-karte>: Kartenbild mit nummerierten Wegpunkten, wahlweise als Route, und Liste der Wegpunkte ──
   Beschreibung: KARTE.md, Architektur: ARCHITEKTUR.md.

   Eingabe:  element.daten = Ausschnitt nach KARTE.md 4.1 (erzeugt von fotoalbum.py, karte_daten). Das Kartenbild
             verweist per id auf ein eingebettetes Bild (AlbumEinbettung, einbettung.js).
   Braucht:  einbettung.js, zeichnen.js und format.js aus widgets/gemeinsam/, vorher geladen.
   Inhalt:   keiner; ohne JavaScript ist nichts zu sehen (G2′, KARTE.md 10.1).
   Aussehen: Farben über --fg, --muted, --mat, --mat-shadow, --btn-bg, --btn-fg; --karte-filter dunkelt im
             Dunkelmodus das Kartenbild ab; Schrift über --album-schrift.
   Bedienung: Klick auf eine Marke hebt den Wegpunkt in der Liste hervor (KARTE.md 7).
   Ereignisse: keine. Zustand: Attribut "aktiv", sobald das Widget läuft. */
(function(){
"use strict";
if(!window.customElements||customElements.get("album-karte"))return;
if(!window.AlbumZeichnen||!window.AlbumFormat){if(window.console)console.error("album-karte braucht zeichnen.js und format.js");return}
var esc=AlbumZeichnen.esc,F=AlbumFormat;

var CSS=
":host{display:block;background:var(--mat,#fff);box-shadow:var(--mat-shadow,0 1px 2px rgba(31,42,36,.12),0 8px 24px rgba(31,42,36,.08));padding:28px;"+
  "color:var(--fg,#1F2A24);font-family:var(--album-schrift,inherit);font-size:16px;line-height:1.35}"+
":host(:not([aktiv])){display:none}"+
"*{box-sizing:border-box}"+
".bild{position:relative;aspect-ratio:3/2;overflow:hidden;background:rgba(127,127,127,.18)}"+
".bild>img{position:absolute;inset:0;width:100%;height:100%;display:block;filter:var(--karte-filter,none)}"+
".bild>svg{position:absolute;inset:0;width:100%;height:100%}"+
".route,.route-rand{fill:none;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke}"+
".route-rand{stroke:var(--btn-fg,#fff);stroke-width:7}"+
".route{stroke:var(--btn-bg,#1F2A24);stroke-width:3}"+
".pin,.nr{min-width:28px;height:28px;padding:0 6px;border-radius:999px;background:var(--btn-bg,#1F2A24);color:var(--btn-fg,#fff);font-size:14px;font-weight:600;line-height:1;display:flex;align-items:center;justify-content:center;flex:none}"+
".pin{position:absolute;transform:translate(-50%,-50%);text-decoration:none;box-shadow:0 0 0 2px var(--btn-fg,#fff);-webkit-tap-highlight-color:transparent}"+
"a.pin::after{content:'';position:absolute;inset:-8px}"+
"a.pin:focus-visible{outline:2px solid var(--fg,#1F2A24);outline-offset:3px}"+
".quelle{position:absolute;right:0;bottom:0;font-size:11px;line-height:1.3;background:rgba(255,255,255,.82);color:#1F2A24;padding:2px 6px}"+
".liste{list-style:none;margin:24px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(240px,100%),1fr));gap:14px 24px}"+
".liste li{display:flex;gap:10px;align-items:flex-start;scroll-margin:24px;border-radius:999px}"+
".liste li.an .nr{box-shadow:0 0 0 3px var(--mat,#fff),0 0 0 5px var(--fg,#1F2A24)}"+
".info{display:flex;flex-direction:column;gap:1px;padding-top:4px;min-width:0}"+
".text{font-size:15px;overflow-wrap:anywhere}"+
".datum{font-size:13px;color:var(--muted,#4A584F)}"+
"@media (max-width:700px){:host{padding:12px}.liste{margin-top:16px;gap:12px}}";

class AlbumKarte extends HTMLElement{
  constructor(){
    super();
    this._daten=null;
    this.attachShadow({mode:"open"}).innerHTML="<style>"+CSS+"</style>";
  }
  get daten(){return this._daten}
  set daten(d){this._daten=d;this._zeichnen()}
  connectedCallback(){
    /* daten wurde gesetzt, bevor das Element definiert war: als Eigenschaft des Objekts übernehmen */
    if(Object.prototype.hasOwnProperty.call(this,"daten")){var d=this.daten;delete this.daten;this.daten=d}
  }
  _zeichnen(){
    var root=this.shadowRoot,D=this._daten;
    [].slice.call(root.childNodes,1).forEach(function(n){root.removeChild(n)});
    if(!D||!D.wegpunkte||!D.wegpunkte.length){this.removeAttribute("aktiv");return}
    var W=D.breite||1500,H=D.hoehe||1000,wp=D.wegpunkte;
    function titel(w,i){return [w.text,w.datum?F.datum(w.datum):""].filter(Boolean).join(" – ")||"Wegpunkt "+(i+1)}
    function prozent(v,g){return (v/g*100).toFixed(2)+"%"}
    var hatListe=wp.some(function(w){return w.text||w.datum});
    var name=D.route?"Karte mit Route":"Karte mit Wegpunkten";

    var bild=document.createElement("div");bild.className="bild";
    var url=window.AlbumEinbettung&&AlbumEinbettung.bildUrl(D.bild);
    var html=url?'<img alt="'+name+'" width="'+W+'" height="'+H+'" src="'+url+'">':"";
    if(D.route){
      var pts=wp.map(function(w){return w.x.toFixed(1)+","+w.y.toFixed(1)}).join(" ");
      html+='<svg viewBox="0 0 '+W+" "+H+'" preserveAspectRatio="none" aria-hidden="true">'+
        '<polyline class="route-rand" points="'+pts+'"/><polyline class="route" points="'+pts+'"/></svg>';
    }
    (D.marken||[]).forEach(function(m){
      var stil='style="left:'+prozent(m.x,W)+";top:"+prozent(m.y,H)+'"',nr=m.nr.join(" · ");
      var t=m.nr.map(function(k){return k+": "+titel(wp[k-1]||{},k-1)}).join("; ");
      html+=hatListe?'<a class="pin" href="#wegpunkt-'+m.nr[0]+'" data-nr="'+m.nr[0]+'" '+stil+' title="'+esc(t)+'" aria-label="Wegpunkt '+esc(t)+'">'+nr+"</a>"
                    :'<span class="pin" '+stil+">"+nr+"</span>";
    });
    if(D.quelle)html+='<span class="quelle">'+esc(D.quelle)+"</span>";
    bild.innerHTML=html;
    root.appendChild(bild);

    if(hatListe){
      var ol=document.createElement("ol");ol.className="liste";
      ol.innerHTML=wp.map(function(w,i){
        return '<li><span class="nr" aria-hidden="true">'+(i+1)+'</span><span class="info">'+
          (w.text?'<span class="text">'+esc(w.text)+"</span>":"")+(w.datum?'<span class="datum">'+esc(F.datum(w.datum))+"</span>":"")+"</span></li>";
      }).join("");
      root.appendChild(ol);
      bild.addEventListener("click",function(e){
        var pin=e.target.closest&&e.target.closest("a.pin");if(!pin)return;
        e.preventDefault();
        var li=ol.children[+pin.getAttribute("data-nr")-1];if(!li)return;
        [].forEach.call(ol.children,function(x){x.classList.toggle("an",x===li)});
        var r=li.getBoundingClientRect();
        if(r.top<0||r.bottom>window.innerHeight)li.scrollIntoView({block:"nearest",behavior:"smooth"});
      });
    }
    this.setAttribute("aktiv","");
  }
}

customElements.define("album-karte",AlbumKarte);
})();
