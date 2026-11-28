/* ── <album-wanderung>: Wanderung mit Karte, Höhenprofil, Regler, Fotos und Halten, ein- oder mehrtägig ──
   Beschreibung: WANDERUNG.md, Architektur: ARCHITEKTUR.md.

   Eingabe:  element.daten = Ausschnitt nach WANDERUNG.md 15.2 (erzeugt von fotoalbum.py, wanderung_daten).
             Kacheln und Fotos verweisen per id auf eingebettete Bilder (AlbumEinbettung, einbettung.js).
             Symbole kommen nur als Name; gezeichnet werden sie aus window.AlbumSymbole (symbole.js).
   Inhalt:   keiner; ohne JavaScript ist nichts zu sehen (ARCHITEKTUR.md 4, G2′).
   Aussehen: Farben über --fg, --muted, --mat, --mat-shadow, --btn-bg, --btn-fg, --nav-bg, --nav-shadow, --linie;
             --karte-filter dunkelt im Dunkelmodus das Kartenbild ab; Schrift über --album-schrift.
             Orange, Grün und Rot der Wanderung sind fest (DESIGN.md 2).
   Ereignisse: "album-grossansicht" (bubbles, composed), detail = {bilder: [{bild, unterschrift}], start},
             wenn ein Foto groß geöffnet werden soll. Die Großansicht hört darauf (ARCHITEKTUR.md 3.3). */
(function(){
"use strict";
if(!window.customElements||customElements.get("album-wanderung"))return;

var OR="#E8590C",ORH="#F08C4A",ORD="#A63D08",GRUEN="#2B8A3E",ROT="#C92A2A";
var TAGFARBE=[ORH,OR,ORD],TAGTEXT=["#1F2A24","#fff","#fff"];
var MARKE_BG="#1F2A24",MARKE_FG="#FFFFFF";  /* Marken auf der Karte: in beiden Modi gleich (WANDERUNG.md 7.2) */
var MONATE=["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"];
var RAND=36;           /* Platz zwischen Route und Kartenrand bei „Alles zeigen" (wie WANDERUNG_KARTE_RAND) */
var BEHALTEN={bett:1,berg:1,flagge:1};  /* Halte, die in „Gesamt" ihr Symbol behalten (WANDERUNG.md 11.2) */

function svg(inhalt,gr,breite){return '<svg aria-hidden="true" width="'+gr+'" height="'+gr+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="'+(breite||2)+'" stroke-linecap="round" stroke-linejoin="round">'+inhalt+"</svg>"}
var I_PLUS=svg('<path d="M5 12h14M12 5v14"/>',18),I_MINUS=svg('<path d="M5 12h14"/>',18),
    I_ALLES=svg('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',18),
    I_ZURUECK=svg('<path d="M15 5l-7 7 7 7"/>',20),I_WEITER=svg('<path d="M9 5l7 7-7 7"/>',20),
    I_X=svg('<path d="M6 6l12 12M18 6L6 18"/>',18),I_GROSS=svg('<path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7"/>',16),
    I_GRIFF=svg('<path d="M9 7l-5 5 5 5M15 7l5 5-5 5"/>',18,2.2);

/* ── Zahlen und Daten wie im Album (SPEC 4) ── */
function zahl(v,st){var s=Math.abs(v).toFixed(st||0).split(".");s[0]=s[0].replace(/\B(?=(\d{3})+(?!\d))/g,".");return (v<0&&+s.join(".")?"−":"")+s.join(",")}
function km(m){return zahl(m/1000,1)+" km"}
function meter(h){return zahl(Math.round(h))+" m"}
function dauer(s){var mi=Math.round(s/60);return Math.floor(mi/60)+":"+("0"+mi%60).slice(-2)+" h"}
function datum(iso){var d=iso.split("-");return (+d[2])+". "+MONATE[+d[1]-1]+" "+d[0]}
function zeitraum(a,b){
  if(!a||!b)return a?datum(a):b?datum(b):"";
  if(a>b){var t=a;a=b;b=t}
  if(a===b)return datum(a);
  var x=a.split("-"),y=b.split("-");
  if(x[0]===y[0]&&x[1]===y[1])return (+x[2])+". – "+datum(b);
  if(x[0]===y[0])return (+x[2])+". "+MONATE[+x[1]-1]+" – "+datum(b);
  return datum(a)+" – "+datum(b);
}
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function schritt(spanne,ziel){var r=spanne/ziel,p=Math.pow(10,Math.floor(Math.log10(r))),f=r/p;return (f<1.5?1:f<3?2:f<7?5:10)*p}

var CSS=
":host{display:block;position:relative;background:var(--mat,#fff);box-shadow:var(--mat-shadow,0 1px 2px rgba(31,42,36,.12),0 8px 24px rgba(31,42,36,.08));padding:28px;color:var(--fg,#1F2A24);font-family:var(--album-schrift,inherit);font-size:15px;line-height:1.35;--leicht:color-mix(in srgb,var(--fg,#1F2A24) 5.5%,transparent)}"+
"*{box-sizing:border-box}"+
"button{font:inherit;color:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent;border:none;background:none;padding:0}"+
"button:focus-visible{outline:2px solid currentColor;outline-offset:3px}"+
".w{display:grid;grid-template-columns:minmax(0,1fr) 300px;grid-template-areas:'tage tage' 'zahlen zahlen' 'karte detail' 'profil profil' 'liste liste';column-gap:24px}"+
".tage{grid-area:tage;display:flex;flex-direction:column;align-items:center;gap:10px;margin-bottom:24px}"+
".schalter{display:flex;gap:2px;padding:3px;border:1px solid var(--muted,#4A584F);border-radius:999px;max-width:100%;overflow-x:auto;scrollbar-width:none}"+
".schalter button{flex:1 0 auto;height:44px;min-width:110px;padding:0 16px;border-radius:999px;font-size:15px}"+
".schalter button[aria-pressed=true]{background:var(--btn-bg,#1F2A24);color:var(--btn-fg,#fff);font-weight:600}"+
".zeile{font-size:14px;color:var(--muted,#4A584F);text-align:center}"+
".zahlen{grid-area:zahlen;display:flex;flex-wrap:wrap;justify-content:center;gap:10px 40px;margin-bottom:24px}"+
".zahl{display:flex;flex-direction:column;align-items:center;gap:1px}.zahl b{font-size:20px;font-weight:600}.zahl span{font-size:13px;color:var(--muted,#4A584F)}"+
/* Karte */
".karte{grid-area:karte;position:relative;overflow:hidden;height:555px;background:var(--leicht);touch-action:pan-x pan-y;cursor:grab;-webkit-user-select:none;user-select:none}"+
".karte.zieht{cursor:grabbing}"+
".kacheln{position:absolute;inset:0;filter:var(--karte-filter,none)}"+
".kacheln img{position:absolute;left:0;top:0;width:256px;height:256px;transform-origin:0 0;pointer-events:none;-webkit-user-drag:none}"+
".linien{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none}"+
".marken{position:absolute;inset:0;pointer-events:none}"+
".mk{position:absolute;left:0;top:0;width:30px;height:30px;margin:-15px 0 0 -15px;border-radius:999px;background:"+MARKE_BG+";color:"+MARKE_FG+";display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 2px #fff;pointer-events:auto;cursor:pointer}"+
".mk.klein{width:10px;height:10px;margin:-5px 0 0 -5px}.mk.klein svg,.mk.klein .pkt{display:none}"+
".mk.klein::after{content:'';position:absolute;inset:-17px}"+
".mk.klein.an{width:16px;height:16px;margin:-8px 0 0 -8px}"+
".mk.an{box-shadow:0 0 0 2px #fff,0 0 0 5px "+OR+";z-index:2}"+
".mk .pkt{width:8px;height:8px;border-radius:999px;background:currentColor}"+
".plakette{position:absolute;left:0;top:0;height:22px;padding:0 7px;border-radius:999px;font-size:12px;font-weight:600;display:flex;align-items:center;box-shadow:0 0 0 2px #fff;margin:-34px 0 0 10px;white-space:nowrap;pointer-events:none}"+
".cursor{position:absolute;left:0;top:0;width:14px;height:14px;margin:-7px 0 0 -7px;border-radius:999px;background:"+OR+";box-shadow:0 0 0 2.5px #fff;z-index:3}"+
".knoepfe{position:absolute;right:12px;top:12px;display:flex;flex-direction:column;gap:8px;z-index:4}"+
".rund{width:44px;height:44px;display:flex;align-items:center;justify-content:center;background:var(--nav-bg,#fff);box-shadow:var(--nav-shadow,0 1px 2px rgba(31,42,36,.16));border-radius:999px}"+
".rund[disabled]{opacity:.35;cursor:default}"+
".quelle{position:absolute;right:0;bottom:0;font-size:11px;line-height:1.3;background:color-mix(in srgb,var(--mat,#fff) 82%,transparent);padding:2px 6px;z-index:4;pointer-events:none}"+
".fenster{position:absolute;left:0;top:0;width:212px;background:var(--mat,#fff);box-shadow:var(--nav-shadow,0 1px 2px rgba(31,42,36,.16)),0 8px 24px rgba(31,42,36,.18);padding:10px;z-index:5;cursor:default;display:none}"+
".fenster.an{display:block}"+
".fenster .bildfl{width:100%;aspect-ratio:1;display:flex;align-items:center;justify-content:center;cursor:zoom-in;background:var(--mat,#fff)}"+
".fenster img{max-width:100%;max-height:100%;display:block}"+
".fenster .leiste{display:flex;align-items:center;justify-content:space-between;margin-top:8px}"+
".fenster .leiste span{font-size:13px;color:var(--muted,#4A584F)}"+
/* Detail */
".detail{grid-area:detail;background:var(--leicht);padding:22px;display:flex;flex-direction:column;gap:14px;min-width:0}"+
".kopfzeile{font-size:13px;font-weight:600;color:var(--muted,#4A584F)}"+
".pp{aspect-ratio:1;background:var(--mat,#fff);box-shadow:var(--mat-shadow,0 1px 2px rgba(31,42,36,.12));padding:9%;display:flex;align-items:center;justify-content:center;position:relative;cursor:zoom-in}"+
".pp img{max-width:100%;max-height:100%;display:block}"+
".pp .gross{position:absolute;right:10px;bottom:10px;width:32px;height:32px}"+
".unterschrift{font-size:15px;color:var(--muted,#4A584F);text-align:center;text-wrap:balance;overflow-wrap:anywhere}"+
".halt{display:flex;flex-direction:column;align-items:center;gap:12px;text-align:center;padding:24px 0 8px}"+
".halt .sym{width:64px;height:64px;border-radius:999px;background:var(--btn-bg,#1F2A24);color:var(--btn-fg,#fff);display:flex;align-items:center;justify-content:center}"+
".halt .sym .pkt{width:14px;height:14px;border-radius:999px;background:currentColor}"+
".halt b{font-size:18px;font-weight:600}.halt p{margin:0;color:var(--muted,#4A584F);overflow-wrap:anywhere}"+
".blaettern{display:flex;justify-content:center;align-items:center;gap:12px;margin-top:auto}"+
".blaettern span{font-size:14px;color:var(--muted,#4A584F);min-width:44px;text-align:center}"+
".leer{color:var(--muted,#4A584F);font-size:14px;text-align:center;margin:auto 0}"+
/* Profil und Regler */
".profil{grid-area:profil;margin-top:32px;position:relative;min-width:0}"+
".psvg{display:block;width:100%;overflow:visible}"+
".psvg text{font-size:12px;fill:var(--muted,#4A584F)}.psvg .tag{font-size:12px;font-weight:600;fill:var(--fg,#1F2A24)}"+
".eintraege{position:absolute;left:0;top:0;right:0;height:0}"+
".ei{position:absolute;top:0;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;gap:3px;cursor:pointer;font-size:12px;font-weight:600;white-space:nowrap;color:var(--fg,#1F2A24)}"+
".ei .mk{position:static;margin:0;width:24px;height:24px;box-shadow:none;background:var(--btn-bg,#1F2A24);color:var(--btn-fg,#fff)}"+
".ei .mk.an,.ei.an .mk{box-shadow:0 0 0 2px var(--mat,#fff),0 0 0 4px "+OR+"}"+
".ei .dot{width:10px;height:10px;border-radius:999px;background:var(--btn-bg,#1F2A24);margin:4px}"+
".ei.an .dot{width:16px;height:16px;margin:1px;box-shadow:0 0 0 2px var(--mat,#fff),0 0 0 4px "+OR+"}"+
".ei .mini{width:50px;height:50px;background:var(--mat,#fff);box-shadow:var(--mat-shadow,0 1px 2px rgba(31,42,36,.12));padding:6px;display:flex;align-items:center;justify-content:center}"+
".ei .mini img{max-width:100%;max-height:100%;display:block}"+
".ei.an .mini{box-shadow:0 0 0 3px "+OR+"}"+
".ei::after{content:'';position:absolute;inset:-8px -6px}"+
".regler{position:relative;height:44px;margin-top:12px;touch-action:pan-y}"+
".schiene{position:absolute;left:0;right:0;top:20px;height:4px;border-radius:2px;background:rgba(127,127,127,.3)}"+
".voll{position:absolute;left:0;top:0;bottom:0;border-radius:2px;background:"+OR+"}"+
".rp{position:absolute;top:50%;width:6px;height:6px;margin:-3px 0 0 -3px;border-radius:999px;background:var(--fg,#1F2A24);opacity:.75}"+
".rt{position:absolute;top:-6px;bottom:-6px;width:1.5px;margin-left:-.75px;background:var(--muted,#4A584F)}"+
".griff{position:absolute;top:0;left:0;width:44px;height:44px;margin-left:-22px;border-radius:999px;background:#fff;color:"+OR+";box-shadow:0 0 0 2.5px "+OR+" inset,0 1px 3px rgba(0,0,0,.18);display:flex;align-items:center;justify-content:center;touch-action:none;cursor:grab}"+
".anzeige{display:flex;justify-content:center;gap:6px 18px;flex-wrap:wrap;font-size:14px;color:var(--muted,#4A584F);margin-top:14px}"+
".anzeige b{color:var(--fg,#1F2A24);font-weight:600}"+
/* Unterwegs */
".liste{grid-area:liste;margin-top:48px}"+
".liste h3{font-size:15px;font-weight:400;color:var(--muted,#4A584F);text-align:center;margin:0 0 18px}"+
".spalten{display:grid;grid-template-columns:repeat(var(--spalten,2),minmax(0,1fr));gap:0 40px;align-items:start}"+
".spalte h4{margin:0 0 12px;font-size:14px;font-weight:600}.spalte h4 span{font-weight:400;color:var(--muted,#4A584F);margin-left:8px;font-size:13px}"+
".spalte ol{list-style:none;margin:0;padding:0}"+
".spalte li{position:relative;display:flex;gap:16px;padding:0 0 18px 46px;cursor:pointer;min-height:58px}"+
".spalte li::before{content:'';position:absolute;left:14px;top:4px;bottom:-4px;width:2px;background:var(--linie,rgba(74,88,79,.45))}"+
".spalte li:last-child::before{display:none}"+
".spalte li .mk{position:absolute;left:0;top:0;margin:0;width:30px;height:30px;background:var(--btn-bg,#1F2A24);color:var(--btn-fg,#fff);box-shadow:0 0 0 4px var(--mat,#fff)}"+
".spalte li.an .mk{box-shadow:0 0 0 2px var(--mat,#fff),0 0 0 5px "+OR+"}"+
".spalte .txt{flex:1;min-width:0;padding-top:2px}"+
".spalte .txt small{display:block;font-size:13px;font-weight:600;color:var(--muted,#4A584F)}"+
".spalte .txt span{display:block;font-size:16px;overflow-wrap:anywhere}"+
".spalte li.an .txt span{font-weight:600}"+
".spalte .mini{flex:none;width:52px;height:52px;background:var(--mat,#fff);box-shadow:var(--mat-shadow,0 1px 2px rgba(31,42,36,.12));padding:7px;display:flex;align-items:center;justify-content:center}"+
".spalte .mini img{max-width:100%;max-height:100%;display:block}"+
/* Handy */
"@media (max-width:700px){"+
":host{padding:12px}"+
".w{grid-template-columns:minmax(0,1fr);grid-template-areas:'tage' 'zahlen' 'karte' 'profil' 'detail' 'liste'}"+
".schalter button{min-width:0;padding:0 14px}"+
".zahlen{gap:8px 28px}.zahl b{font-size:17px}"+
".karte{height:auto;aspect-ratio:5/4}"+
".profil{margin-top:20px}"+
".detail{margin-top:24px;padding:14px;display:grid;grid-template-columns:112px minmax(0,1fr);gap:4px 14px;align-items:start}"+
".detail .pp,.detail .halt{grid-row:1/span 3}"+
".detail .pp .gross{display:none}"+
".detail .halt{padding:0;justify-content:center;height:112px}.detail .halt .sym{width:56px;height:56px}"+
".detail .halt b,.detail .halt p{display:none}"+
".detail .kopfzeile{font-size:13px}"+
".detail .unterschrift{text-align:left;color:var(--fg,#1F2A24);font-size:16px}"+
".detail .blaettern{justify-content:flex-start;margin-top:6px}"+
".liste{margin-top:32px}.liste h3{text-align:left}"+
".spalten{grid-template-columns:minmax(0,1fr)}"+
".spalte+.spalte{margin-top:12px}"+
"}";

class AlbumWanderung extends HTMLElement{
  constructor(){
    super();
    this._daten=null;this._gestartet=false;
    this.attachShadow({mode:"open"}).innerHTML="<style>"+CSS+"</style>";
  }
  get daten(){return this._daten}
  set daten(d){this._daten=d;this._starten()}
  connectedCallback(){
    if(Object.prototype.hasOwnProperty.call(this,"daten")){var d=this.daten;delete this.daten;this.daten=d}
    this._starten();
  }
  _starten(){
    if(this._gestartet||!this._daten||!this.isConnected)return;
    if(!this._daten.etappen||!this._daten.etappen.length)return;
    this._gestartet=true;
    try{aufbauen(this,this._daten)}catch(e){if(window.console)console.error(e)}
  }
}

function aufbauen(host,D){
  var root=host.shadowRoot,WZ=D.welt_z||18;
  var handyMQ=window.matchMedia("(max-width:700px)");
  var mehrtaegig=D.etappen.length>1;

  /* Kacheln: "z/x/y" -> id, Grenzen je Zoomstufe */
  var kacheln={},grenzen={},zoomstufen=[];
  (D.kacheln||[]).forEach(function(k){
    kacheln[k[0]+"/"+k[1]+"/"+k[2]]=k[3];
    var g=grenzen[k[0]];
    if(!g){g=grenzen[k[0]]={x0:k[1],x1:k[1],y0:k[2],y1:k[2]};zoomstufen.push(k[0])}
    g.x0=Math.min(g.x0,k[1]);g.x1=Math.max(g.x1,k[1]);g.y0=Math.min(g.y0,k[2]);g.y1=Math.max(g.y1,k[2]);
  });
  zoomstufen.sort(function(a,b){return a-b});

  /* Alle Fotos der Tour in ihrer Reihenfolge, für die Großansicht (WANDERUNG.md 12) */
  var tourFotos=D.eintraege.filter(function(e){return e.art==="foto"});

  /* ── Grundgerüst ── */
  var w=document.createElement("div");w.className="w";
  w.innerHTML=
    (mehrtaegig?'<div class="tage"><div class="schalter" role="group" aria-label="Ansicht"></div><div class="zeile"></div></div>':"")+
    '<div class="zahlen"></div>'+
    '<div class="karte"><div class="kacheln"></div><svg class="linien"></svg><div class="marken"></div>'+
      '<div class="knoepfe"><button type="button" class="rund plus" aria-label="Vergrößern">'+I_PLUS+'</button>'+
      '<button type="button" class="rund minus" aria-label="Verkleinern">'+I_MINUS+'</button>'+
      '<button type="button" class="rund alles" aria-label="Alles zeigen">'+I_ALLES+'</button></div>'+
      (D.quelle?'<span class="quelle">'+esc(D.quelle)+'</span>':"")+
      '<div class="fenster"><div class="bildfl"></div><div class="leiste">'+
      '<button type="button" class="rund f-zurueck" aria-label="Voriges Foto">'+I_ZURUECK+'</button><span></span>'+
      '<button type="button" class="rund f-weiter" aria-label="Nächstes Foto">'+I_WEITER+'</button>'+
      '<button type="button" class="rund f-zu" aria-label="Schließen">'+I_X+'</button></div></div></div>'+
    '<div class="detail"></div>'+
    '<div class="profil"><svg class="psvg"></svg><div class="eintraege"></div>'+
      '<div class="regler"><div class="schiene"><div class="voll"></div></div><button type="button" class="griff" aria-label="Position auf der Strecke">'+I_GRIFF+'</button></div>'+
      '<div class="anzeige"></div></div>'+
    '<div class="liste"><h3>Unterwegs</h3><div class="spalten"></div></div>';
  root.appendChild(w);
  host.setAttribute("aktiv","");
  function q(s){return root.querySelector(s)}
  var elKarte=q(".karte"),elKacheln=q(".kacheln"),elLinien=q(".linien"),elMarken=q(".marken"),elFenster=q(".fenster"),
      elDetail=q(".detail"),elPsvg=q(".psvg"),elEintr=q(".eintraege"),elRegler=q(".regler"),elSchiene=q(".schiene"),
      elVoll=q(".voll"),elGriff=q(".griff"),elAnzeige=q(".anzeige"),elSpalten=q(".spalten"),elZahlen=q(".zahlen");

  /* ── Zustand ── */
  var st={ansicht:0,auswahl:-1,zuletzt:-1,pos:0,fenster:false,stufe:0,cam:{x:0,y:0,z:0},
          eintraege:[],etappen:[],off:[],laenge:0,marken:[],plaketten:[],einpassen:false,hatHoehe:false};

  /* Symbol aus der gemeinsamen Tabelle (symbole.js); unbekannt oder ohne Tabelle: einfacher Punkt */
  function symbolHtml(name,gr){var s=window.AlbumSymbole&&AlbumSymbole[name];return s?svg(s,gr||17,2.2):'<span class="pkt"></span>'}
  function eintragSymbol(e){return e.art==="foto"?"kamera":e.symbol||"punkt"}
  function etappenNr(e){return D.etappen.length>1?"Tag "+(e+1):""}

  /* Werte an einer Position der Ansicht (Meter ab Anfang der Ansicht) */
  function anStelle(p){
    var a=st.etappen,i=a.length-1;
    for(var k=0;k<a.length;k++){if(p<=st.off[k]+D.etappen[a[k]].laenge+1e-6){i=k;break}}
    var E=D.etappen[a[i]],m=Math.max(0,Math.min(E.laenge,p-st.off[i])),M=E.m,lo=0,hi=M.length-1;
    while(hi-lo>1){var mid=(lo+hi)>>1;if(M[mid]<=m)lo=mid;else hi=mid}
    var f=M[hi]>M[lo]?(m-M[lo])/(M[hi]-M[lo]):0;
    function ip(arr){return arr?arr[lo]+f*(arr[hi]-arr[lo]):null}
    return {etappe:a[i],m:m,x:ip(E.x),y:ip(E.y),h:ip(E.h),s:ip(E.s)};
  }

  /* ── Ansicht wechseln ── */
  function ansichtSetzen(n){
    st.ansicht=n;
    var A=D.ansichten[n];
    st.etappen=A.etappen;st.off=[];var o=0;
    A.etappen.forEach(function(e){st.off.push(o);o+=D.etappen[e].laenge});
    st.laenge=o;
    st.eintraege=D.eintraege.filter(function(e){return A.etappen.indexOf(e.etappe)>=0}).map(function(e){
      var i=A.etappen.indexOf(e.etappe);return {e:e,pos:st.off[i]+e.m}});
    st.gesamt=mehrtaegig&&A.etappen.length>1;
    /* Profil nur, wenn alle Etappen der Ansicht Höhen haben */
    st.hatHoehe=A.etappen.every(function(e){return D.etappen[e].h&&D.etappen[e].h.length});
    st.fenster=false;
    if(mehrtaegig)[].forEach.call(root.querySelectorAll(".schalter button"),function(b,i){b.setAttribute("aria-pressed",i===n?"true":"false")});
    zeileZeigen();kennzahlenZeigen();markenBauen();routeBauen();listeBauen();
    profilBauen();
    st.auswahl=-1;st.zuletzt=-1;
    var start=st.eintraege.length?0:-1;
    if(start>=0){st.auswahl=start;st.zuletzt=start;st.pos=st.eintraege[start].pos}else st.pos=0;
    allesZeigen(false);
    auswahlZeigen();
  }

  /* ── Tag-Schalter und Zeile (WANDERUNG.md 11.1) ── */
  if(mehrtaegig){
    var sch=q(".schalter");
    D.ansichten.forEach(function(A,i){
      var b=document.createElement("button");b.type="button";
      b.textContent=A.etappen.length>1?"Gesamt":D.etappen[A.etappen[0]].titel;
      b.addEventListener("click",function(){if(st.ansicht!==i)ansichtSetzen(i)});
      sch.appendChild(b);
    });
  }
  function zeileZeigen(){
    if(!mehrtaegig)return;
    var A=D.ansichten[st.ansicht],teile=[];
    if(A.etappen.length>1){
      teile.push(A.etappen.length+" Tage");
      if(D.kennzahlen.strecke!=null)teile.push(km(D.kennzahlen.strecke));
      var a=D.etappen[A.etappen[0]].von,b=D.etappen[A.etappen[A.etappen.length-1]].bis;
      if(a||b)teile.push(esc(a||"…")+" → "+esc(b||"…"));
    }else{
      var E=D.etappen[A.etappen[0]];
      teile.push(esc(E.titel));
      if(E.datum)teile.push(datum(E.datum));
      if(E.von||E.bis)teile.push(esc(E.von||"…")+" → "+esc(E.bis||"…"));
    }
    q(".zeile").innerHTML=teile.join(" · ");
  }

  /* ── Kennzahlen (WANDERUNG.md 6.3) ── */
  function kennzahlenZeigen(){
    var A=D.ansichten[st.ansicht],K,d="";
    if(A.etappen.length>1){
      K=D.kennzahlen;
      var ds=A.etappen.map(function(e){return D.etappen[e].datum}).filter(Boolean);
      if(ds.length)d=zeitraum(ds[0],ds[ds.length-1]);
    }else{K=D.etappen[A.etappen[0]].kennzahlen;if(D.etappen[A.etappen[0]].datum)d=datum(D.etappen[A.etappen[0]].datum)}
    var z=[];
    if(mehrtaegig&&d)z.push([d,"Datum"]);
    if(K.strecke!=null)z.push([km(K.strecke),"Strecke"]);
    if(K.aufstieg!=null)z.push([meter(K.aufstieg),"Aufstieg"]);
    if(K.abstieg!=null)z.push([meter(K.abstieg),"Abstieg"]);
    if(K.hoechster!=null)z.push([meter(K.hoechster),"Höchster Punkt"]);
    if(K.dauer!=null)z.push([dauer(K.dauer),"Dauer"]);
    elZahlen.innerHTML=z.map(function(x){return '<div class="zahl"><b>'+esc(x[0])+"</b><span>"+x[1]+"</span></div>"}).join("");
  }

  /* ── Karte ── */
  function kartenGroesse(){return {w:elKarte.clientWidth,h:elKarte.clientHeight}}
  /* Solange die Karte keine Größe hat (z. B. in einem zugeklappten Abschnitt), wird nichts berechnet;
     „Alles zeigen" wird nachgeholt, sobald sie sichtbar ist (ResizeObserver). */
  function karteHatGroesse(){return elKarte.clientWidth>0&&elKarte.clientHeight>0}
  function faktor(z){return Math.pow(2,z-WZ)}
  function ansichtsRahmen(){
    var x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
    st.etappen.forEach(function(e){var E=D.etappen[e];for(var i=0;i<E.x.length;i++){
      if(E.x[i]<x0)x0=E.x[i];if(E.x[i]>x1)x1=E.x[i];if(E.y[i]<y0)y0=E.y[i];if(E.y[i]>y1)y1=E.y[i]}});
    return {x0:x0,x1:x1,y0:y0,y1:y1};
  }
  /* Zoomstufen der Ansicht für dieses Gerät; Stufe 0 wird kleiner, falls die Karte schmaler ist als angenommen */
  function stufen(){
    var A=D.ansichten[st.ansicht],z=(handyMQ.matches?A.stufen.handy:A.stufen.desktop)||A.stufen.desktop,aus=[];
    z.forEach(function(s){if(aus.indexOf(s)<0)aus.push(s)});
    if(!karteHatGroesse())return aus;
    var r=ansichtsRahmen(),g=kartenGroesse(),
        fit=Math.min((g.w-2*RAND)/Math.max(1,r.x1-r.x0),(g.h-2*RAND)/Math.max(1,r.y1-r.y0)),
        z0=Math.log2(Math.max(1e-9,fit))+WZ;
    return aus.map(function(s,i){return i===0?Math.min(s,z0):s});
  }
  function kachelZ(z){ /* Zoomstufe der Kacheln für eine (auch gebrochene) Anzeigestufe */
    if(!zoomstufen.length)return null;
    var best=zoomstufen[0];
    zoomstufen.forEach(function(k){if(Math.abs(k-z)<Math.abs(best-z)-1e-9||(Math.abs(k-z)<=Math.abs(best-z)+1e-9&&k>best))best=k});
    return best;
  }
  function begrenzen(){
    var g=kartenGroesse(),f=faktor(st.cam.z),hw=g.w/2/f,hh=g.h/2/f,b;
    var kz=kachelZ(Math.round(st.cam.z));
    if(D.grundkarte!==false&&kz!=null&&grenzen[kz]){
      var s=256*Math.pow(2,WZ-kz),G=grenzen[kz];b={x0:G.x0*s,x1:(G.x1+1)*s,y0:G.y0*s,y1:(G.y1+1)*s};
    }else{var r=ansichtsRahmen(),m=RAND/f;b={x0:r.x0-m,x1:r.x1+m,y0:r.y0-m,y1:r.y1+m}}
    function eng(v,a,c){var lo=a,hi=c;if(lo>hi){var t=lo;lo=hi;hi=t}return Math.max(lo,Math.min(hi,v))}
    st.cam.x=eng(st.cam.x,b.x0+hw,b.x1-hw);st.cam.y=eng(st.cam.y,b.y0+hh,b.y1-hh);
  }
  function aufSchirm(x,y){var g=kartenGroesse(),f=faktor(st.cam.z);return {x:(x-st.cam.x)*f+g.w/2,y:(y-st.cam.y)*f+g.h/2}}
  function inWelt(sx,sy){var g=kartenGroesse(),f=faktor(st.cam.z);return {x:(sx-g.w/2)/f+st.cam.x,y:(sy-g.h/2)/f+st.cam.y}}

  var bilder={},sichtbar=[];
  function kachelnZeichnen(){
    sichtbar.forEach(function(im){im.style.display="none"});sichtbar=[];
    if(D.grundkarte===false)return;
    var kz=kachelZ(st.cam.z);if(kz==null)return;
    var g=kartenGroesse(),s=256*Math.pow(2,WZ-kz),f=faktor(st.cam.z),gr=s*f,
        a=inWelt(0,0),b=inWelt(g.w,g.h),n=Math.pow(2,kz);
    /* Schutz: mehr als 64 × 64 sichtbare Kacheln heißt, der Maßstab ist unsinnig */
    if((Math.floor(b.x/s)-Math.floor(a.x/s))*(Math.floor(b.y/s)-Math.floor(a.y/s))>4096)return;
    for(var tx=Math.floor(a.x/s);tx<=Math.floor(b.x/s);tx++)for(var ty=Math.max(0,Math.floor(a.y/s));ty<=Math.min(n-1,Math.floor(b.y/s));ty++){
      var key=kz+"/"+tx+"/"+ty,id=kacheln[key];if(!id)continue;
      var im=bilder[key];
      if(!im){
        var url=window.AlbumEinbettung&&AlbumEinbettung.bildUrl(id);if(!url)continue;
        im=bilder[key]=document.createElement("img");im.alt="";im.decoding="async";im.draggable=false;im.src=url;elKacheln.appendChild(im);
      }
      var p=aufSchirm(tx*s,ty*s);
      /* leicht überlappen, damit keine Haarlinien zwischen Kacheln entstehen */
      im.style.transform="translate("+p.x+"px,"+p.y+"px) scale("+((gr+0.5)/256)+")";
      im.style.display="";sichtbar.push(im);
    }
  }

  /* Route als SVG; Weltkoordinaten relativ zum Ursprung, die Gruppe wird nur verschoben und skaliert */
  var routeUrsprung={x:0,y:0},routeGruppe=null,punktGruppe=null;
  function routeBauen(){
    var r=ansichtsRahmen();routeUrsprung={x:r.x0,y:r.y0};
    var teile=[];
    function linie(E,stil){
      var grenz=[0].concat(E.luecken||[]).concat([E.x.length]),aus="";
      for(var k=0;k+1<grenz.length;k++){
        var pts=[];for(var i=grenz[k];i<grenz[k+1];i++)pts.push((E.x[i]-routeUrsprung.x)+","+(E.y[i]-routeUrsprung.y));
        aus+=stil(pts.join(" "));
      }
      return aus;
    }
    var aktiv=st.etappen;
    /* andere Etappen in der Ansicht eines Tages: gestrichelt und gedämpft (11.3) */
    D.etappen.forEach(function(E,i){
      if(aktiv.indexOf(i)>=0)return;
      teile.push(linie(E,function(p){return '<polyline points="'+p+'" fill="none" stroke="var(--muted,#4A584F)" stroke-opacity=".7" stroke-width="2.5" stroke-dasharray="2 6" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'}));
    });
    aktiv.forEach(function(e,j){
      var E=D.etappen[e],farbe=st.gesamt?TAGFARBE[e%3]:OR;
      teile.push(linie(E,function(p){return '<polyline points="'+p+'" fill="none" stroke="rgba(255,255,255,.92)" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'}));
      teile.push(linie(E,function(p){return '<polyline points="'+p+'" fill="none" stroke="'+farbe+'" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'}));
    });
    elLinien.innerHTML='<g class="rg">'+teile.join("")+'</g><g class="pg"></g>';
    routeGruppe=elLinien.querySelector(".rg");punktGruppe=elLinien.querySelector(".pg");
    /* Anfang grün, Ende rot */
    var Ea=D.etappen[aktiv[0]],Eb=D.etappen[aktiv[aktiv.length-1]];
    st.endpunkte=[{x:Ea.x[0],y:Ea.y[0],f:GRUEN},{x:Eb.x[Eb.x.length-1],y:Eb.y[Eb.y.length-1],f:ROT}];
    punktGruppe.innerHTML=st.endpunkte.map(function(p){return '<circle r="6" fill="'+p.f+'" stroke="#fff" stroke-width="2.5"/>'}).join("");
  }
  function routeZeichnen(){
    if(!routeGruppe)return;
    var f=faktor(st.cam.z),p=aufSchirm(routeUrsprung.x,routeUrsprung.y);
    routeGruppe.setAttribute("transform","translate("+p.x+" "+p.y+") scale("+f+")");
    var c=punktGruppe.children;
    st.endpunkte.forEach(function(e,i){var s=aufSchirm(e.x,e.y);c[i].setAttribute("cx",s.x);c[i].setAttribute("cy",s.y)});
  }

  /* Marken der Einträge, Plaketten der Tage, Cursor */
  var elCursor=document.createElement("div");elCursor.className="cursor";
  function markenBauen(){
    elMarken.innerHTML="";st.marken=[];st.plaketten=[];
    st.eintraege.forEach(function(x,i){
      var e=x.e,sym=eintragSymbol(e),klein=st.gesamt&&!(e.art==="halt"&&BEHALTEN[sym]);
      var b=document.createElement("button");b.type="button";b.className="mk"+(klein?" klein":"");
      b.setAttribute("aria-label",e.art==="foto"?"Foto: "+(e.unterschrift||""):(e.titel||e.text||""));
      b.innerHTML=symbolHtml(sym);
      var p=anStelle(x.pos);b._wx=p.x;b._wy=p.y;
      b.addEventListener("click",function(ev){ev.stopPropagation();waehlen(i,{fenster:e.art==="foto",karte:false})});
      elMarken.appendChild(b);st.marken.push(b);
    });
    if(st.gesamt)st.etappen.forEach(function(e){
      var E=D.etappen[e],d=document.createElement("div");d.className="plakette";d.textContent="Tag "+(e+1);
      d.style.background=TAGFARBE[e%3];d.style.color=TAGTEXT[e%3];d._wx=E.x[0];d._wy=E.y[0];
      elMarken.appendChild(d);st.plaketten.push(d);
    });
    elMarken.appendChild(elCursor);
  }
  function markenZeichnen(){
    st.marken.concat(st.plaketten).forEach(function(b){var s=aufSchirm(b._wx,b._wy);b.style.transform="translate("+s.x+"px,"+s.y+"px)"});
    var p=anStelle(st.pos),s=aufSchirm(p.x,p.y);
    elCursor.style.transform="translate("+s.x+"px,"+s.y+"px)";
    elCursor.style.display=st.auswahl<0?"":"none";
    fensterZeichnen();
  }
  function karteZeichnen(){
    if(!karteHatGroesse())return;
    if(st.einpassen){st.einpassen=false;allesZeigen(false);return}
    begrenzen();kachelnZeichnen();routeZeichnen();markenZeichnen();knoepfeZeigen();
  }
  var rafKarte=0;
  function karteBald(){if(!rafKarte)rafKarte=requestAnimationFrame(function(){rafKarte=0;karteZeichnen()})}

  /* Zoomen und Verschieben */
  var anim=0;
  function fliegen(ziel,animiert){
    cancelAnimationFrame(anim);
    if(!animiert){st.cam={x:ziel.x,y:ziel.y,z:ziel.z};karteZeichnen();return}
    var von={x:st.cam.x,y:st.cam.y,z:st.cam.z},t0=performance.now(),T=220;
    (function schritt(t){
      var u=Math.min(1,(t-t0)/T);u=u<.5?2*u*u:1-Math.pow(-2*u+2,2)/2;
      var z=von.z+(ziel.z-von.z)*u,
          /* Mittelpunkt im Maßstab interpolieren, damit der Weg ruhig aussieht */
          fa=faktor(von.z),fz=faktor(ziel.z),fu=faktor(z),w=(fz===fa)?u:(1/fa-1/fu)/(1/fa-1/fz);
      st.cam={x:von.x+(ziel.x-von.x)*w,y:von.y+(ziel.y-von.y)*w,z:z};
      karteZeichnen();
      if(u<1)anim=requestAnimationFrame(schritt);
    })(t0);
  }
  function zuStufe(n,um,animiert){ /* um = Bildschirmpunkt, der beim Zoomen stehen bleibt */
    if(!karteHatGroesse())return;
    var S=stufen();n=Math.max(0,Math.min(S.length-1,n));
    var z=S[n],g=kartenGroesse(),c={x:st.cam.x,y:st.cam.y};
    if(um){var w0=inWelt(um.x,um.y),f=faktor(z);c={x:w0.x-(um.x-g.w/2)/f,y:w0.y-(um.y-g.h/2)/f}}
    st.stufe=n;
    var alt=st.cam;st.cam={x:c.x,y:c.y,z:z};begrenzen();var ziel=st.cam;st.cam=alt;
    fliegen(ziel,animiert!==false);
  }
  function allesZeigen(animiert){
    if(!karteHatGroesse()){st.stufe=0;st.einpassen=true;return}
    var r=ansichtsRahmen(),S=stufen();st.stufe=0;
    var alt=st.cam;st.cam={x:(r.x0+r.x1)/2,y:(r.y0+r.y1)/2,z:S[0]};begrenzen();var ziel=st.cam;st.cam=alt;
    fliegen(ziel,animiert);
  }
  function knoepfeZeigen(){
    var S=stufen();
    q(".plus").disabled=st.stufe>=S.length-1;q(".minus").disabled=st.stufe<=0;
  }
  /* Punkt auf der Karte ins Bild holen, falls er draußen liegt */
  function insBild(x,y,animiert){
    if(!karteHatGroesse())return;
    var s=aufSchirm(x,y),g=kartenGroesse(),m=48;
    if(s.x>=m&&s.x<=g.w-m&&s.y>=m&&s.y<=g.h-m)return;
    var alt=st.cam;st.cam={x:x,y:y,z:st.cam.z};begrenzen();var ziel=st.cam;st.cam=alt;
    fliegen(ziel,animiert);
  }
  q(".plus").addEventListener("click",function(){zuStufe(st.stufe+1)});
  q(".minus").addEventListener("click",function(){zuStufe(st.stufe-1)});
  q(".alles").addEventListener("click",function(){allesZeigen(true)});
  [".knoepfe",".fenster",".quelle"].forEach(function(s){var el=q(s);if(el){
    el.addEventListener("pointerdown",function(e){e.stopPropagation()});
    el.addEventListener("dblclick",function(e){e.stopPropagation()});
    el.addEventListener("touchstart",function(e){e.stopPropagation()},{passive:true});
  }});

  /* Maus und Stift: ziehen verschiebt, Doppelklick zoomt hinein, Strg/⌘ + Mausrad zoomt */
  var zug=null;
  elKarte.addEventListener("pointerdown",function(e){
    if(e.pointerType==="touch"||e.button!==0)return;
    cancelAnimationFrame(anim);
    zug={id:e.pointerId,x:e.clientX,y:e.clientY,cx:st.cam.x,cy:st.cam.y,bewegt:false};
  });
  elKarte.addEventListener("pointermove",function(e){
    if(!zug||e.pointerId!==zug.id)return;
    var dx=e.clientX-zug.x,dy=e.clientY-zug.y;
    if(!zug.bewegt&&Math.abs(dx)+Math.abs(dy)<4)return;
    /* erst beim Ziehen einfangen, sonst ginge der Klick auf eine Marke an die Karte */
    if(!zug.bewegt){zug.bewegt=true;elKarte.classList.add("zieht");try{elKarte.setPointerCapture(e.pointerId)}catch(x){}}
    var f=faktor(st.cam.z);st.cam.x=zug.cx-dx/f;st.cam.y=zug.cy-dy/f;karteBald();
  });
  var gezogen=false;
  function zugEnde(e){if(zug&&e.pointerId===zug.id){gezogen=zug.bewegt;zug=null;elKarte.classList.remove("zieht")}}
  elKarte.addEventListener("pointerup",zugEnde);elKarte.addEventListener("pointercancel",zugEnde);
  function ortIn(e){var r=elKarte.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top}}
  elKarte.addEventListener("dblclick",function(e){e.preventDefault();zuStufe(st.stufe+1,ortIn(e))});
  var radZeit=0,radSumme=0,radGesperrt=false;
  elKarte.addEventListener("wheel",function(e){
    if(!e.ctrlKey&&!e.metaKey)return;
    e.preventDefault();
    /* höchstens eine Stufe je Bewegung: nach einer Stufe gesperrt, bis das Rad 300 ms ruht */
    var jetzt=performance.now();
    if(jetzt-radZeit>300){radSumme=0;radGesperrt=false}
    radZeit=jetzt;
    if(radGesperrt)return;
    radSumme+=e.deltaY;
    if(Math.abs(radSumme)<30)return;
    radGesperrt=true;
    zuStufe(st.stufe+(radSumme<0?1:-1),ortIn(e));
  },{passive:false});

  /* Finger: einer scrollt die Seite (touch-action), zwei verschieben und zoomen */
  var zwei=null;
  function mitte(t){var r=elKarte.getBoundingClientRect();return {x:(t[0].clientX+t[1].clientX)/2-r.left,y:(t[0].clientY+t[1].clientY)/2-r.top,
    d:Math.hypot(t[0].clientX-t[1].clientX,t[0].clientY-t[1].clientY)}}
  elKarte.addEventListener("touchstart",function(e){
    if(e.touches.length===2){
      cancelAnimationFrame(anim);
      var m=mitte(e.touches);zwei={m:m,w:inWelt(m.x,m.y),z:st.cam.z};
    }
  },{passive:true});
  elKarte.addEventListener("touchmove",function(e){
    if(!zwei||e.touches.length!==2)return;
    if(e.cancelable)e.preventDefault();
    var m=mitte(e.touches),S=stufen(),g=kartenGroesse();
    var z=Math.max(S[0]-.5,Math.min(S[S.length-1]+.5,zwei.z+Math.log2(Math.max(1e-3,m.d/zwei.m.d)))),f=faktor(z);
    st.cam={x:zwei.w.x-(m.x-g.w/2)/f,y:zwei.w.y-(m.y-g.h/2)/f,z:z};
    karteBald();
  },{passive:false});
  function zweiEnde(e){
    if(!zwei||e.touches.length>=2)return;
    var S=stufen(),best=0;
    S.forEach(function(s,i){if(Math.abs(s-st.cam.z)<Math.abs(S[best]-st.cam.z))best=i});
    var g=kartenGroesse();zwei=null;
    zuStufe(best,{x:g.w/2,y:g.h/2});
  }
  elKarte.addEventListener("touchend",zweiEnde);elKarte.addEventListener("touchcancel",zweiEnde);
  elKarte.addEventListener("click",function(e){
    if(gezogen){gezogen=false;return}
    if(!e.target.closest(".mk,.fenster,.knoepfe"))fensterZu();
  });

  /* ── Foto-Fenster an der Marke (WANDERUNG.md 7.3) ── */
  function fensterZeichnen(){
    var i=st.auswahl;
    if(!st.fenster||i<0||st.eintraege[i].e.art!=="foto"){elFenster.classList.remove("an");return}
    var b=st.marken[i],s=aufSchirm(b._wx,b._wy),g=kartenGroesse(),fw=elFenster.offsetWidth||212,fh=elFenster.offsetHeight||270;
    var x=Math.max(8,Math.min(g.w-fw-8,s.x-fw/2)),y=s.y-fh-24;
    if(y<8)y=Math.min(g.h-fh-8,s.y+24);
    elFenster.style.transform="translate("+x+"px,"+y+"px)";
    elFenster.classList.add("an");
  }
  function fensterInhalt(){
    var i=st.auswahl;if(i<0)return;var e=st.eintraege[i].e;if(e.art!=="foto")return;
    var url=window.AlbumEinbettung&&AlbumEinbettung.bildUrl(e.vorschau);
    elFenster.querySelector(".bildfl").innerHTML=url?'<img alt="'+esc(e.unterschrift||"")+'" src="'+url+'">':"";
    var fotos=fotosDerAnsicht(),k=fotos.indexOf(i);
    elFenster.querySelector(".leiste span").textContent=(k+1)+" / "+fotos.length;
    elFenster.querySelector(".f-zurueck").disabled=k<=0;elFenster.querySelector(".f-weiter").disabled=k>=fotos.length-1;
  }
  function fotosDerAnsicht(){var a=[];st.eintraege.forEach(function(x,i){if(x.e.art==="foto")a.push(i)});return a}
  function fensterZu(){if(st.fenster){st.fenster=false;fensterZeichnen()}}
  elFenster.querySelector(".f-zu").addEventListener("click",fensterZu);
  elFenster.querySelector(".f-zurueck").addEventListener("click",function(){var f=fotosDerAnsicht(),k=f.indexOf(st.auswahl);if(k>0)waehlen(f[k-1],{fenster:true})});
  elFenster.querySelector(".f-weiter").addEventListener("click",function(){var f=fotosDerAnsicht(),k=f.indexOf(st.auswahl);if(k<f.length-1)waehlen(f[k+1],{fenster:true})});
  elFenster.querySelector(".bildfl").addEventListener("click",function(){if(st.auswahl>=0)grossOeffnen(st.eintraege[st.auswahl].e)});

  function grossOeffnen(e){
    var k=tourFotos.indexOf(e);if(k<0)return;
    host.dispatchEvent(new CustomEvent("album-grossansicht",{bubbles:true,composed:true,detail:{
      bilder:tourFotos.map(function(f){return {bild:f.gross,unterschrift:f.unterschrift||""}}),start:k}}));
  }

  /* ── Höhenprofil, Leiste der Einträge und Regler (WANDERUNG.md 8) ── */
  var P={};  /* Maße des Profils */
  function profilBauen(){
    var breite=elPsvg.clientWidth||elPsvg.getBoundingClientRect().width;if(!breite)return;
    var handy=handyMQ.matches,gross=!handy&&!st.gesamt;
    var x0=handy?34:46,x1=breite-(handy?8:12);
    function X(p){return x0+(x1-x0)*p/Math.max(1,st.laenge)}
    /* Leiste (8.2): Einträge an ihrer Stelle, in Reihen, damit sich nichts überdeckt */
    elEintr.innerHTML="";st.leiste=[];
    var reihen=[],reiheH=gross?60:30,unten=[];
    st.eintraege.forEach(function(x,i){
      var e=x.e,d=document.createElement("div");d.className="ei";d.style.left=X(x.pos)+"px";
      if(e.art==="foto"){
        if(gross){var u=window.AlbumEinbettung&&AlbumEinbettung.bildUrl(e.vorschau);d.innerHTML='<span class="mini">'+(u?'<img alt="" src="'+u+'">':"")+"</span>"}
        else d.innerHTML='<span class="dot"></span>';
      }else d.innerHTML='<span class="mk">'+symbolHtml(e.symbol||"punkt",14)+"</span>"+(gross&&e.titel?"<span>"+esc(e.titel)+"</span>":"");
      d.addEventListener("click",function(){waehlen(i)});
      elEintr.appendChild(d);st.leiste.push(d);
      var w=d.offsetWidth||24,l=X(x.pos)-w/2,r=-1;
      for(var k=0;k<reihen.length;k++)if(l>=reihen[k]+4){r=k;break}
      if(r<0){if(reihen.length<3)r=reihen.length;else{r=0;for(k=1;k<reihen.length;k++)if(reihen[k]<reihen[r])r=k}}
      reihen[r]=Math.max(reihen[r]==null?-1e9:reihen[r],l+w);
      var oben=4+r*reiheH+(e.art==="foto"?0:gross?3:0);
      d.style.top=oben+"px";unten[i]=oben+(e.art==="foto"&&!gross?17:e.art==="foto"?50:24);
    });
    var L=Math.max(gross?60:30,4+reihen.length*reiheH)+(gross?6:2);
    var ph=st.hatHoehe?(handy?96:132):24,y0=L+(st.hatHoehe?18:10),y1=y0+ph,hoehe=y1+(st.gesamt?40:26);
    P={x0:x0,x1:x1,y0:y0,y1:y1,L:L,X:X};
    var hmin=Infinity,hmax=-Infinity;
    if(st.hatHoehe)st.etappen.forEach(function(e){D.etappen[e].h.forEach(function(h){if(h<hmin)hmin=h;if(h>hmax)hmax=h})});
    if(hmax-hmin<20){var mm=(hmax+hmin)/2;hmin=mm-10;hmax=mm+10}
    var pad=(hmax-hmin)*.12;P.hmin=hmin-pad;P.hmax=hmax+pad*.6;
    function Y(h){return y1-(y1-y0)*(h-P.hmin)/(P.hmax-P.hmin)}
    P.Y=Y;
    var aus=[];
    /* Tagesstreifen in „Gesamt" */
    if(st.gesamt)st.etappen.forEach(function(e,j){
      var a=X(st.off[j]),b=X(st.off[j]+D.etappen[e].laenge);
      if(j%2)aus.push('<rect x="'+a+'" y="'+(y0-6)+'" width="'+(b-a)+'" height="'+(y1-y0+6)+'" fill="rgba(127,127,127,.09)"/>');
    });
    /* Raster und Höhen */
    if(st.hatHoehe){
      var sh=schritt(P.hmax-P.hmin,handy?3:4);
      for(var h=Math.ceil(P.hmin/sh)*sh;h<=P.hmax;h+=sh){
        var y=Math.round(Y(h))+.5;
        aus.push('<line x1="'+x0+'" x2="'+x1+'" y1="'+y+'" y2="'+y+'" stroke="rgba(127,127,127,.28)"/>');
        aus.push('<text x="'+(x0-6)+'" y="'+y+'" text-anchor="end" dominant-baseline="middle">'+zahl(h)+"</text>");
      }
    }else aus.push('<line x1="'+x0+'" x2="'+x1+'" y1="'+(y1+.5)+'" y2="'+(y1+.5)+'" stroke="rgba(127,127,127,.4)"/>');
    /* km-Achse */
    var sk=schritt(st.laenge/1000,(x1-x0)/(handy?70:110))*1000;
    if(!(sk>0))sk=Math.max(1,st.laenge);  /* Schutz vor einer Endlosschleife bei Strecke 0 */
    for(var k=0;k<=st.laenge+1;k+=sk){
      var last=k+sk>st.laenge+1;
      aus.push('<text x="'+X(k)+'" y="'+(y1+18)+'" text-anchor="middle">'+zahl(k/1000,sk<1000?1:0)+(last?" km":"")+"</text>");
    }
    /* Profil je Etappe */
    if(st.hatHoehe)st.etappen.forEach(function(e,j){
      var E=D.etappen[e],farbe=st.gesamt?TAGFARBE[e%3]:OR,pts=[];
      for(var i=0;i<E.m.length;i++)pts.push(X(st.off[j]+E.m[i]).toFixed(1)+","+Y(E.h[i]).toFixed(1));
      var a=X(st.off[j]).toFixed(1),b=X(st.off[j]+E.laenge).toFixed(1);
      aus.push('<path d="M'+a+","+y1+" L"+pts.join(" L")+" L"+b+","+y1+' Z" fill="'+farbe+'" fill-opacity=".2"/>');
      aus.push('<polyline points="'+pts.join(" ")+'" fill="none" stroke="'+farbe+'" stroke-width="2" stroke-linejoin="round"/>');
    });
    /* Tagesgrenzen und Beschriftung */
    if(st.gesamt)st.etappen.forEach(function(e,j){
      if(j)aus.push('<line x1="'+X(st.off[j])+'" x2="'+X(st.off[j])+'" y1="'+(y0-6)+'" y2="'+(y1+22)+'" stroke="var(--muted,#4A584F)" stroke-opacity=".6"/>');
      var mx=X(st.off[j]+D.etappen[e].laenge/2);
      aus.push('<text class="tag" x="'+mx+'" y="'+(y1+36)+'" text-anchor="middle">Tag '+(e+1)+(handy?"":" · "+km(D.etappen[e].laenge))+"</text>");
    });
    /* Einträge: gepunktete Linie von der Leiste zum Profil */
    st.eintraege.forEach(function(x,i){
      var p=anStelle(x.pos),xx=X(x.pos).toFixed(1),yy=st.hatHoehe?Y(p.h):y1;
      aus.push('<line x1="'+xx+'" x2="'+xx+'" y1="'+(unten[i]+3)+'" y2="'+yy+'" stroke="var(--muted,#4A584F)" stroke-opacity=".7" stroke-dasharray="1.5 3"/>');
      aus.push('<circle cx="'+xx+'" cy="'+yy+'" r="3" fill="var(--fg,#1F2A24)" stroke="var(--mat,#fff)" stroke-width="1.2"/>');
    });
    aus.push('<g class="pcur"><line stroke="var(--muted,#4A584F)" stroke-width="1.2"/><circle r="5" fill="#fff" stroke="'+OR+'" stroke-width="2"/></g>');
    elPsvg.setAttribute("height",hoehe);elPsvg.setAttribute("viewBox","0 0 "+breite+" "+hoehe);
    elPsvg.innerHTML=aus.join("");
    /* Regler: Schiene unter dem Plotbereich */
    elRegler.style.marginLeft=x0+"px";elRegler.style.width=(x1-x0)+"px";
    [].forEach.call(elSchiene.querySelectorAll(".rp,.rt"),function(n){n.remove()});
    st.eintraege.forEach(function(x){var r=document.createElement("span");r.className="rp";r.style.left=(100*x.pos/Math.max(1,st.laenge))+"%";elSchiene.appendChild(r)});
    if(st.gesamt)st.off.forEach(function(o,j){if(!j)return;var r=document.createElement("span");r.className="rt";r.style.left=(100*o/st.laenge)+"%";elSchiene.appendChild(r)});
    cursorZeichnen();
  }
  function cursorZeichnen(){
    if(!P.X)return;
    var p=anStelle(st.pos),x=P.X(st.pos),y=st.hatHoehe?P.Y(p.h):P.y1;
    var g=elPsvg.querySelector(".pcur");
    if(g){var l=g.firstChild,c=g.lastChild;l.setAttribute("x1",x);l.setAttribute("x2",x);l.setAttribute("y1",P.L+4);l.setAttribute("y2",P.y1+6);
      c.setAttribute("cx",x);c.setAttribute("cy",y)}
    var anteil=100*st.pos/Math.max(1,st.laenge);
    elVoll.style.width=anteil+"%";elGriff.style.left=anteil+"%";
    var t=[];
    if(st.gesamt)t.push("<b>"+etappenNr(p.etappe)+"</b>");
    t.push("<b>"+km(p.m)+"</b>");
    if(p.h!=null)t.push("<span>"+meter(p.h)+"</span>");
    if(p.s!=null){var s=Math.round(p.s);t.push("<span>"+(s>0?"+":s<0?"−":"")+Math.abs(s)+" % Steigung</span>")}
    elAnzeige.innerHTML=t.join("");
  }

  /* Regler ziehen: hebt die Auswahl auf, freier Cursor (8.4) */
  var regler=null;
  function reglerPos(e){var r=elSchiene.getBoundingClientRect();return Math.max(0,Math.min(1,(e.clientX-r.left)/r.width))*st.laenge}
  function reglerStart(e){
    if(e.pointerType==="mouse"&&e.button!==0)return;
    regler={id:e.pointerId};
    try{e.currentTarget.setPointerCapture(e.pointerId)}catch(x){}
    freierCursor(reglerPos(e));e.preventDefault();
  }
  function reglerZug(e){if(regler&&e.pointerId===regler.id)freierCursor(reglerPos(e))}
  function reglerEnde(e){if(regler&&e.pointerId===regler.id)regler=null}
  [elGriff,elRegler].forEach(function(el){
    el.addEventListener("pointerdown",function(e){if(el===elRegler&&e.target===elGriff)return;
      if(el===elRegler&&e.pointerType==="touch"&&e.target!==elGriff)return; /* am Handy nur der Griff, damit Scrollen geht */
      reglerStart(e)});
    el.addEventListener("pointermove",reglerZug);el.addEventListener("pointerup",reglerEnde);el.addEventListener("pointercancel",reglerEnde);
  });
  elSchiene.parentNode.addEventListener("click",function(e){if(e.target!==elGriff&&!regler&&e.pointerType!=="mouse")freierCursor(reglerPos(e))});
  /* Klick ins Profil setzt den Cursor ebenfalls */
  elPsvg.addEventListener("click",function(e){
    var r=elPsvg.getBoundingClientRect(),x=e.clientX-r.left;
    if(!P.X||x<P.x0-4||x>P.x1+4)return;
    freierCursor(Math.max(0,Math.min(1,(x-P.x0)/(P.x1-P.x0)))*st.laenge);
  });
  function freierCursor(pos){
    st.pos=pos;
    if(st.auswahl>=0){st.auswahl=-1;st.fenster=false;auswahlZeigen()}
    cursorZeichnen();
    var p=anStelle(pos);insBild(p.x,p.y,false);markenZeichnen();
  }

  /* ── Detail (WANDERUNG.md 9) ── */
  function detailZeigen(){
    var n=st.eintraege.length,i=st.auswahl>=0?st.auswahl:st.zuletzt,html="";
    if(i<0){elDetail.innerHTML='<p class="leer">Keine Fotos oder Halte auf dieser Strecke.</p>';return}
    var x=st.eintraege[i],e=x.e,p=anStelle(x.pos),kopf=[e.art==="foto"?"Foto":"Halt"];
    if(st.gesamt)kopf.push(etappenNr(e.etappe));
    kopf.push(km(e.m));if(p.h!=null)kopf.push(meter(p.h));
    if(e.art==="foto"){
      var u=window.AlbumEinbettung&&AlbumEinbettung.bildUrl(e.vorschau);
      html='<div class="pp" role="button" tabindex="0" aria-label="Foto groß zeigen">'+(u?'<img alt="'+esc(e.unterschrift||"")+'" src="'+u+'">':"")+
        '<span class="rund gross">'+I_GROSS+"</span></div>"+
        '<div class="kopfzeile">'+kopf.join(" · ")+"</div>"+(e.unterschrift?'<div class="unterschrift">'+esc(e.unterschrift)+"</div>":"");
    }else{
      html='<div class="halt"><span class="sym">'+symbolHtml(e.symbol||"punkt",30)+"</span>"+(e.titel?"<b>"+esc(e.titel)+"</b>":"")+(e.text?"<p>"+esc(e.text)+"</p>":"")+"</div>"+
        '<div class="kopfzeile">'+kopf.join(" · ")+"</div>"+
        (handyMQ.matches?'<div class="unterschrift">'+esc([e.titel,e.text].filter(Boolean).join(" – "))+"</div>":"");
    }
    var zaehler=st.auswahl>=0?(st.auswahl+1)+" / "+n:"– / "+n;
    html+='<div class="blaettern"><button type="button" class="rund d-zurueck" aria-label="Voriger Eintrag">'+I_ZURUECK+"</button><span>"+zaehler+
      '</span><button type="button" class="rund d-weiter" aria-label="Nächster Eintrag">'+I_WEITER+"</button></div>";
    elDetail.innerHTML=html;
    /* am Desktop steht die Kopfzeile oben */
    if(!handyMQ.matches){var k=elDetail.querySelector(".kopfzeile");elDetail.insertBefore(k,elDetail.firstChild)}
    var pp=elDetail.querySelector(".pp");if(pp)pp.addEventListener("click",function(){grossOeffnen(e)});
    var zb=elDetail.querySelector(".d-zurueck"),wb=elDetail.querySelector(".d-weiter");
    var vor=voriger(),nach=naechster();
    zb.disabled=vor<0;wb.disabled=nach<0;
    zb.addEventListener("click",function(){var v=voriger();if(v>=0)waehlen(v)});
    wb.addEventListener("click",function(){var v=naechster();if(v>=0)waehlen(v)});
  }
  /* Blättern; ohne Auswahl vom freien Cursor aus */
  function voriger(){
    if(st.auswahl>=0)return st.auswahl-1;
    for(var i=st.eintraege.length-1;i>=0;i--)if(st.eintraege[i].pos<st.pos-1)return i;return -1;
  }
  function naechster(){
    if(st.auswahl>=0)return st.auswahl+1<st.eintraege.length?st.auswahl+1:-1;
    for(var i=0;i<st.eintraege.length;i++)if(st.eintraege[i].pos>st.pos+1)return i;return -1;
  }

  /* ── „Unterwegs" (WANDERUNG.md 10) ── */
  function listeBauen(){
    var spalten=[],handy=handyMQ.matches;
    if(st.gesamt)st.etappen.forEach(function(e){
      var E=D.etappen[e];
      spalten.push({kopf:"Tag "+(e+1)+"<span>"+[E.datum?datum(E.datum).replace(/ \d{4}$/,""):"",km(E.laenge)].filter(Boolean).join(" · ")+"</span>",
        idx:st.eintraege.map(function(x,i){return x.e.etappe===e?i:-1}).filter(function(i){return i>=0})});
    });
    else{
      var alle=st.eintraege.map(function(x,i){return i});
      if(handy||alle.length<4)spalten.push({idx:alle});
      else{var h=Math.ceil(alle.length/2);spalten.push({idx:alle.slice(0,h)},{idx:alle.slice(h)})}
    }
    elSpalten.style.setProperty("--spalten",Math.max(1,spalten.length));
    st.zeilen=[];
    elSpalten.innerHTML="";
    spalten.forEach(function(s){
      var d=document.createElement("div");d.className="spalte";
      d.innerHTML=(s.kopf?"<h4>"+s.kopf+"</h4>":"")+"<ol></ol>";
      var ol=d.querySelector("ol");
      s.idx.forEach(function(i){
        var e=st.eintraege[i].e,p=anStelle(st.eintraege[i].pos),li=document.createElement("li");
        var titel=e.art==="foto"?(e.unterschrift||"Foto"):[e.titel,e.text].filter(Boolean).join(" – ");
        var u=e.art==="foto"&&window.AlbumEinbettung&&AlbumEinbettung.bildUrl(e.vorschau);
        li.innerHTML='<span class="mk">'+symbolHtml(eintragSymbol(e),14)+'</span><div class="txt"><small>'+km(e.m)+(p.h!=null?" · "+meter(p.h):"")+
          "</small><span>"+esc(titel)+"</span></div>"+(e.art==="foto"?'<span class="mini">'+(u?'<img alt="" src="'+u+'">':"")+"</span>":"");
        li.addEventListener("click",function(){waehlen(i)});
        ol.appendChild(li);st.zeilen[i]=li;
      });
      elSpalten.appendChild(d);
    });
  }

  /* ── Auswahl ── */
  function waehlen(i,opt){
    opt=opt||{};
    st.auswahl=i;st.zuletzt=i;st.pos=st.eintraege[i].pos;
    st.fenster=!!opt.fenster;
    auswahlZeigen();
    if(opt.karte!==false){var b=st.marken[i];insBild(b._wx,b._wy,true)}
    markenZeichnen();
  }
  function auswahlZeigen(){
    st.marken.forEach(function(b,i){b.classList.toggle("an",i===st.auswahl)});
    (st.leiste||[]).forEach(function(b,i){b.classList.toggle("an",i===st.auswahl)});
    (st.zeilen||[]).forEach(function(b,i){if(b)b.classList.toggle("an",i===st.auswahl)});
    detailZeigen();fensterInhalt();cursorZeichnen();markenZeichnen();
  }

  /* ── Größe und Gerät ── */
  var breiteAlt=0;
  function neuZeichnen(){profilBauen();auswahlZeigen();karteZeichnen()}
  if(window.ResizeObserver)new ResizeObserver(function(){
    var b=host.clientWidth;if(b===breiteAlt)return;breiteAlt=b;
    requestAnimationFrame(neuZeichnen);
  }).observe(host);
  else window.addEventListener("resize",neuZeichnen);
  var mqWechsel=function(){listeBauen();allesZeigen(false);neuZeichnen()};
  if(handyMQ.addEventListener)handyMQ.addEventListener("change",mqWechsel);else if(handyMQ.addListener)handyMQ.addListener(mqWechsel);

  ansichtSetzen(0);
}

customElements.define("album-wanderung",AlbumWanderung);
})();
