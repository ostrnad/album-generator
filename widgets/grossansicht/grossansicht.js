/* ── <album-grossansicht>: ein Foto bildschirmfüllend, mit Blättern, Speichern und Hell/Dunkel ──
   Beschreibung: GROSSANSICHT.md, gemeinsame Grundlage: GRUNDANSICHT.md, Architektur: ARCHITEKTUR.md.

   Eingabe:  Ereignis "album-grossansicht" am document (GRUNDANSICHT.md 7.1), ausgelöst von Raster, Wanderung …:
             detail = {bilder: [{bild, vorschau, unterschrift, datum, name, breite, hoehe}], start}
             bild und vorschau sind ids von <img>- oder <script>-Elementen der Seite (AlbumEinbettung).
   Braucht:  einbettung.js, zeichnen.js, format.js und knoepfe.js aus widgets/gemeinsam/, vorher geladen.
   Inhalt:   die Großansicht ohne JavaScript (GRUNDANSICHT.md 5.2); das Shadow DOM ersetzt sie, sobald die
             Component läuft. Daraus werden nur die Bilder per id genommen.
   Attribute: "thema" zeigt den Hell/Dunkel-Knopf.
   Aussehen: Farben über --lb-bg, --lb-muted, --fg, --mat, --mat-shadow, --btn-bg, --btn-fg, --nav-bg,
             --nav-shadow; Schrift über --album-schrift.
   Ereignisse: löst "album-thema" aus (bubbles, composed, kein detail).
   Zustand:  Attribut "aktiv", sobald die Component läuft; "offen", solange sie offen ist (entfernen schließt). */
(function(){
"use strict";
if(!window.customElements||customElements.get("album-grossansicht"))return;
if(!window.AlbumEinbettung||!window.AlbumZeichnen||!window.AlbumFormat||!window.AlbumKnoepfe){
  if(window.console)console.error("album-grossansicht braucht einbettung.js, zeichnen.js, format.js und knoepfe.js");return}

var K=AlbumKnoepfe,root=document.documentElement;
var CSS=K.CSS+
":host{display:none}"+
":host([offen]){display:block;position:fixed;inset:0;z-index:10;color:var(--fg,#1F2A24);font-family:var(--album-schrift,inherit);font-size:16px;line-height:1.35}"+
"*{box-sizing:border-box}"+
".lb{position:absolute;inset:0;background:var(--lb-bg,#CFD8D1);display:grid;grid-template-columns:48px minmax(0,1fr) 48px;grid-template-rows:auto minmax(0,1fr) auto;"+
  "grid-template-areas:\"top top top\" \"prev stage next\" \"cap cap cap\";gap:12px 24px;padding:20px 28px 28px;--pad:28px;--k-rand:var(--lb-muted,#3F4D44);--k-groesse:48px}"+
".lb-top{grid-area:top;display:flex;justify-content:space-between;align-items:center;gap:16px}"+
".lb-zahl{font-size:15px;color:var(--lb-muted,#3F4D44)}"+
".lb-aktionen{display:flex;align-items:center;gap:8px}"+
".thema{display:none}:host([thema]) .thema{display:flex}"+
".i-sonne{display:none}.dunkel .i-sonne{display:block}.dunkel .i-mond{display:none}"+
".nav{align-self:center}.zurueck{grid-area:prev}.weiter{grid-area:next}"+
".lb-buehne{grid-area:stage;display:flex;align-items:center;justify-content:center;min-width:0;min-height:0;touch-action:pan-y pinch-zoom}"+
".lb-mat{background:var(--mat,#fff);box-shadow:var(--mat-shadow,0 1px 2px rgba(31,42,36,.12),0 8px 24px rgba(31,42,36,.08)),0 16px 48px rgba(0,0,0,.14);padding:var(--pad);line-height:0}"+
".lb-mat.unbekannt{visibility:hidden}"+
".lb-mat img{display:block;background:rgba(127,127,127,.18)}"+
".lb-text{grid-area:cap;display:flex;flex-direction:column;align-items:center;gap:2px;text-align:center;min-height:46px;justify-content:center}"+
".lb-unterschrift{font-size:18px;text-wrap:balance;overflow-wrap:anywhere}"+
".lb-datum{font-size:14px;color:var(--lb-muted,#3F4D44)}"+
"@media (max-width:700px){"+
".lb{grid-template-columns:1fr 1fr;grid-template-rows:auto minmax(0,1fr) auto auto;grid-template-areas:\"top top\" \"stage stage\" \"cap cap\" \"prev next\";gap:14px;padding:16px;--pad:14px}"+
".zurueck{justify-self:start}.weiter{justify-self:end}.lb-unterschrift{font-size:17px}}";

var HTML='<div class="lb" role="dialog" aria-modal="true" aria-label="Großansicht">'+
  '<div class="lb-top"><span class="lb-zahl"></span><div class="lb-aktionen">'+
  '<button type="button" class="k-rund thema" aria-label="Helles oder dunkles Design umschalten">'+K.symbol("mond",18,"i-mond")+K.symbol("sonne",18,"i-sonne")+"</button>"+
  '<button type="button" class="k-betont speichern">'+K.symbol("speichern")+"<span>Speichern</span></button>"+
  '<button type="button" class="k-rund zu" aria-label="Schließen">'+K.symbol("zu")+"</button></div></div>"+
  '<button type="button" class="k-schwebend nav zurueck" aria-label="Vorheriges Bild">'+K.symbol("zurueck")+"</button>"+
  '<div class="lb-buehne"><div class="lb-mat"><img alt=""></div></div>'+
  '<button type="button" class="k-schwebend nav weiter" aria-label="Nächstes Bild">'+K.symbol("weiter")+"</button>"+
  '<div class="lb-text"><span class="lb-unterschrift"></span><span class="lb-datum"></span></div></div>';

/* größte Quelle eines <img srcset> (im Raster die 1280er), sonst seine Quelle (GROSSANSICHT.md 4.2) */
function groessteQuelle(img){
  var s=img.getAttribute("srcset");if(!s)return img.currentSrc||img.src;
  var t=s.trim().split(/\s+/),beste="",bw=-1;
  for(var k=0;k<t.length;k++){
    var u=t[k],d=t[k+1]||"",w=0;
    if(/^\d+(\.\d+)?[wx],?$/.test(d)){w=parseFloat(d);k++}
    u=u.replace(/,$/,"");if(w>bw){bw=w;beste=u}
  }
  return beste||img.src;
}
/* Theme wie der Rumpf: data-theme am <html>, sonst die Systemeinstellung (GROSSANSICHT.md 7.7) */
var dunkelMQ=window.matchMedia?matchMedia("(prefers-color-scheme: dark)"):null;
function istDunkel(){var t=root.getAttribute("data-theme");if(t)return t==="dark";return !!(dunkelMQ&&dunkelMQ.matches)}
var MAX_BLOBS=4;
function vorschauUrl(id){
  if(!id)return null;
  var el=document.getElementById(id);
  if(el&&el.tagName==="IMG")return groessteQuelle(el);
  return AlbumEinbettung.bildUrl(id);
}

class AlbumGrossansicht extends HTMLElement{
  static get observedAttributes(){return ["offen"]}
  constructor(){
    super();
    var sr=this.attachShadow({mode:"open"});sr.innerHTML="<style>"+CSS+"</style>"+HTML;
    var $=function(s){return sr.querySelector(s)};
    this._el={lb:$(".lb"),zahl:$(".lb-zahl"),buehne:$(".lb-buehne"),mat:$(".lb-mat"),bild:$(".lb-mat img"),
      unterschrift:$(".lb-unterschrift"),datum:$(".lb-datum"),zurueck:$(".zurueck"),weiter:$(".weiter"),
      zu:$(".zu"),speichern:$(".speichern"),thema:$(".thema")};
    this._liste=[];this._akt=-1;this._zug=0;this._masse=null;this._ausloeser=null;this._imVerlauf=false;this._blobs=[];
    var self=this,el=this._el;
    this._aufEreignis=function(e){self._ereignis(e)};
    this._einpassenH=function(){self._einpassen()};
    this._zurueckH=function(){self._zu(true)};
    this._tasteH=function(e){self._taste(e)};
    this._themaH=function(){el.lb.classList.toggle("dunkel",istDunkel())};
    this._beobachter=window.MutationObserver?new MutationObserver(this._themaH):null;
    el.speichern.addEventListener("click",function(){self._speichern()});
    el.thema.addEventListener("click",function(){
      self.dispatchEvent(new CustomEvent("album-thema",{bubbles:true,composed:true}));
    });
    /* Wischen zum Blättern, nicht solange die Seite per Pinch gezoomt ist (GROSSANSICHT.md 7.2) */
    var tx=0,ty=0,einFinger=false;
    el.buehne.addEventListener("touchstart",function(e){einFinger=e.touches.length===1;if(einFinger){tx=e.touches[0].clientX;ty=e.touches[0].clientY}},{passive:true});
    el.buehne.addEventListener("touchend",function(e){
      if(!einFinger||e.changedTouches.length!==1)return;
      if(window.visualViewport&&visualViewport.scale>1.01)return;
      var dx=e.changedTouches[0].clientX-tx,dy=e.changedTouches[0].clientY-ty;
      if(Math.abs(dx)>50&&Math.abs(dx)>1.5*Math.abs(dy))self._zeige(dx<0?self._akt+1:self._akt-1);
    },{passive:true});
    el.zu.addEventListener("click",function(){self._zu(false)});
    el.zurueck.addEventListener("click",function(){self._zeige(self._akt-1)});
    el.weiter.addEventListener("click",function(){self._zeige(self._akt+1)});
    el.buehne.addEventListener("click",function(e){if(e.target===el.buehne)self._zu(false)});
    /* ohne Maße aus dem Ereignis: nach dem geladenen Bild einpassen (GROSSANSICHT.md 7.5) */
    el.bild.addEventListener("load",function(){if(self._akt>=0&&!self._masse)self._einpassen()});
  }
  connectedCallback(){
    document.addEventListener("album-grossansicht",this._aufEreignis);
    window.addEventListener("resize",this._einpassenH);
    window.addEventListener("popstate",this._zurueckH);
    document.addEventListener("keydown",this._tasteH);
    if(this._beobachter)this._beobachter.observe(root,{attributes:true,attributeFilter:["data-theme"]});
    if(dunkelMQ){if(dunkelMQ.addEventListener)dunkelMQ.addEventListener("change",this._themaH);else if(dunkelMQ.addListener)dunkelMQ.addListener(this._themaH)}
    this._themaH();
    this.setAttribute("aktiv","");
  }
  disconnectedCallback(){
    this._zu(true);
    document.removeEventListener("album-grossansicht",this._aufEreignis);
    window.removeEventListener("resize",this._einpassenH);
    window.removeEventListener("popstate",this._zurueckH);
    document.removeEventListener("keydown",this._tasteH);
    if(this._beobachter)this._beobachter.disconnect();
    if(dunkelMQ){if(dunkelMQ.removeEventListener)dunkelMQ.removeEventListener("change",this._themaH);else if(dunkelMQ.removeListener)dunkelMQ.removeListener(this._themaH)}
  }
  attributeChangedCallback(name,alt,neu){
    /* "offen" von außen entfernt: schließen (GROSSANSICHT.md 7.3) */
    if(name==="offen"&&neu===null&&this._akt>=0)this._zu(false);
  }

  _ereignis(e){
    var d=e.detail,b=d&&d.bilder;
    if(!Array.isArray(b)||!b.length)return;
    var s=Math.floor(+d.start);if(!(s>=0))s=0;if(s>b.length-1)s=b.length-1;
    this._liste=b.slice();
    if(this._akt<0){
      /* Auslöser bekommt beim Schließen den Fokus zurück (GROSSANSICHT.md 7.1) */
      var pfad=e.composedPath?e.composedPath():[];
      this._ausloeser=pfad[0]&&pfad[0].nodeType===1?pfad[0]:e.target;
      this._auf();
    }
    this._zeige(s);
  }
  _auf(){
    this.setAttribute("offen","");root.style.overflow="hidden";
    this._akt=0;
    this._el.zu.focus();
    try{history.pushState({fotoalbum:1},"");this._imVerlauf=true}catch(x){this._imVerlauf=false}
  }
  _zeige(i){
    var L=this._liste,el=this._el;
    if(this._akt<0||i<0||i>=L.length)return;
    var b=L[i]||{},zug=++this._zug,self=this;
    this._akt=i;
    this._masse=b.breite>0&&b.hoehe>0?{w:+b.breite,h:+b.hoehe}:null;
    var v=vorschauUrl(b.vorschau);
    if(!this._masse)el.mat.classList.add("unbekannt");
    if(v)el.bild.src=v;else el.bild.removeAttribute("src");
    el.bild.alt=b.unterschrift||"Foto "+(i+1);
    el.zahl.textContent=(i+1)+" / "+L.length;
    el.unterschrift.textContent=b.unterschrift||"";
    el.datum.textContent=b.datum?AlbumFormat.datum(String(b.datum)):"";
    el.zurueck.disabled=i===0;el.weiter.disabled=i===L.length-1;
    this._einpassen();
    /* großes Bild erst kurz danach holen, damit schnelles Blättern nicht jedes dekodiert (GROSSANSICHT.md 7.4) */
    setTimeout(function(){
      if(self._zug!==zug)return;
      var u=null;try{u=self._bildUrl(b.bild)}catch(x){}
      if(!u)return;
      var p=new Image();p.onload=function(){if(self._zug===zug)el.bild.src=u};p.src=u;
    },30);
  }
  _bildUrl(id){
    if(!id)return null;
    var el=document.getElementById(id);
    if(el&&el.tagName==="IMG")return el.getAttribute("src")||el.src;
    var u=AlbumEinbettung.bildUrl(id);
    if(!u||!el||el.tagName!=="SCRIPT")return u;
    /* höchstens 4 Blob-URLs für große Bilder, nie die des aktuellen freigeben (GROSSANSICHT.md 7.4) */
    var B=this._blobs,k=B.indexOf(id);if(k>=0)B.splice(k,1);B.push(id);
    var aktuell=this._akt>=0&&this._liste[this._akt]?this._liste[this._akt].bild:null;
    for(var n=0;B.length>MAX_BLOBS&&n<B.length;){
      if(B[n]===aktuell||B[n]===id){n++;continue}
      AlbumEinbettung.freigeben(B[n]);B.splice(n,1);
    }
    return u;
  }
  _speichern(){
    if(this._akt<0)return;
    var b=this._liste[this._akt]||{},name=b.name||"foto.jpg";
    try{
      var u=this._bildUrl(b.bild);if(!u)return;
      if(/^data:/.test(u)){
        /* Data-URL: kurz eine eigene Blob-URL, eine Minute später wieder frei (GROSSANSICHT.md 7.6) */
        var komma=u.indexOf(","),kopf=u.slice(5,komma),roh=u.slice(komma+1),bin,typ=kopf.split(";")[0]||"image/jpeg";
        bin=/;base64$/.test(kopf)?atob(roh):decodeURIComponent(roh);
        var a=new Uint8Array(bin.length);for(var i=0;i<bin.length;i++)a[i]=bin.charCodeAt(i);
        var blob=URL.createObjectURL(new Blob([a],{type:typ}));
        this._laden(blob,name);
        setTimeout(function(){URL.revokeObjectURL(blob)},60000);
      }else this._laden(u,name);
    }catch(x){}
  }
  _laden(u,name){
    var a=document.createElement("a");a.href=u;a.download=name;a.style.display="none";
    document.body.appendChild(a);a.click();a.remove();
  }
  _taste(e){
    if(this._akt<0)return;
    if(e.key==="Escape"){e.preventDefault();this._zu(false)}
    else if(e.key==="ArrowLeft")this._zeige(this._akt-1);
    else if(e.key==="ArrowRight")this._zeige(this._akt+1);
    else if(e.key==="Tab"){
      /* Fokus bleibt in der Großansicht (GROSSANSICHT.md 7.8) */
      var fok=[].filter.call(this.shadowRoot.querySelectorAll("button"),function(b){return !b.disabled&&b.getClientRects().length>0});
      if(!fok.length)return;
      var erst=fok[0],letzt=fok[fok.length-1],aktiv=this.shadowRoot.activeElement;
      if(e.shiftKey&&aktiv===erst){e.preventDefault();letzt.focus()}
      else if(!e.shiftKey&&aktiv===letzt){e.preventDefault();erst.focus()}
      else if(!aktiv){e.preventDefault();erst.focus()}
    }
  }
  _einpassen(){
    if(this._akt<0)return;
    var el=this._el,m=this._masse;
    if(!m&&el.bild.complete&&el.bild.naturalWidth&&el.bild.getAttribute("src"))m={w:el.bild.naturalWidth,h:el.bild.naturalHeight};
    if(!m){el.mat.classList.add("unbekannt");return}
    el.mat.classList.remove("unbekannt");
    var pad=parseFloat(getComputedStyle(el.lb).getPropertyValue("--pad"))||0,r=el.buehne.getBoundingClientRect();
    var s=Math.min((r.width-2*pad)/m.w,(r.height-2*pad)/m.h,1);if(!(s>0))s=.01;
    el.bild.style.width=Math.round(m.w*s)+"px";el.bild.style.height=Math.round(m.h*s)+"px";
  }
  _zu(ausVerlauf){
    if(this._akt<0)return;
    this._akt=-1;this._zug++;
    this.removeAttribute("offen");root.style.overflow="";
    this._el.bild.removeAttribute("src");
    var a=this._ausloeser;this._ausloeser=null;
    if(a&&a.isConnected&&a.focus)try{a.focus({preventScroll:true})}catch(x){}
    /* eigenen Verlaufseintrag zurücknehmen, wenn nicht über die Zurück-Taste geschlossen (GROSSANSICHT.md 7.3) */
    if(this._imVerlauf&&!ausVerlauf){this._imVerlauf=false;try{history.back()}catch(x){}}
    this._imVerlauf=false;
  }
}

customElements.define("album-grossansicht",AlbumGrossansicht);
})();
