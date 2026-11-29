/* ── Zeitleiste: senkrechte Linie mit einer Marke je Eintrag (STATIONEN.md 8.2) ──
   Gemeinsamer Baustein für das Shadow DOM einer Component: Stationen und die „Unterwegs"-Liste der Wanderung.
   Braucht zeichnen.js (und für Symbole symbole.js); auf fremden Seiten mit einbinden.

   AlbumZeitleiste.CSS     CSS der Liste <ol class="zl">; Standardwerte sind die der Stationen.
                           Varianten über CSS-Variablen am Host:
                           --zl-grund      Ring um die Marken (Farbe des Grundes, Standard --bg)
                           --zl-marke      Größe der Symbol-Marke (28px), --zl-marke-oben ihr Abstand nach oben (-5px)
                           --zl-einzug     Abstand vom linken Rand zum Text (46px)
                           --zl-abstand    Abstand zwischen den Einträgen (20px)
                           --zl-schrift, --zl-zeile   Größe und Zeilenhöhe der Hauptzeile (16px, 1.45)
                           --zl-luft       Abstand zwischen oberer Zeile und Hauptzeile (2px)
                           --zl-text-oben  Abstand des Textes nach oben (0)
                           --zl-linie-oben, --zl-linie-unten   Enden der Linie je Eintrag (0, 0)
                           --zl-min-hoehe  Mindesthöhe eines Eintrags (0)
                           --zl-auswahl    Farbe des Auswahlrings (Klasse "an" am <li>)
   AlbumZeitleiste.eintrag({symbol, punkt, oben, text, rechts, strich})  liefert ein <li>:
                           symbol  Name aus der Symbol-Tabelle; "punkt" oder unbekannt = Punkt
                           punkt   "klein" (Kreis 12 px, Stationen) oder "marke" (Marke mit Punkt, Wanderung)
                           oben    kleine Zeile über dem Text (Text), text  Hauptzeile (Text)
                           rechts  optionales HTML rechts neben dem Text, strich  Strichstärke des Symbols (2.4) */
(function(){
"use strict";
if(window.AlbumZeitleiste)return;

var CSS=
".zl{list-style:none;margin:0;padding:0}"+
".zl>li{position:relative;display:flex;align-items:flex-start;gap:16px;padding:0 0 var(--zl-abstand,20px) var(--zl-einzug,46px);min-height:var(--zl-min-hoehe,0)}"+
".zl>li::before{content:'';position:absolute;left:14px;width:2px;top:var(--zl-linie-oben,0);bottom:var(--zl-linie-unten,0);background:var(--linie,rgba(74,88,79,.45))}"+
".zl>li:last-child::before{display:none}"+
".zl-marke{position:absolute;left:calc(15px - var(--zl-marke,28px) / 2);top:var(--zl-marke-oben,-5px);width:var(--zl-marke,28px);height:var(--zl-marke,28px);border-radius:999px;"+
  "background:var(--btn-bg,#1F2A24);color:var(--btn-fg,#fff);display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 4px var(--zl-grund,var(--bg,#DCE3DD))}"+
".zl-marke.klein{left:9px;top:3px;width:12px;height:12px;background:var(--fg,#1F2A24)}"+
".zl-pkt{width:8px;height:8px;border-radius:999px;background:currentColor}"+
".zl-text{flex:1;min-width:0;display:flex;flex-direction:column;gap:var(--zl-luft,2px);padding-top:var(--zl-text-oben,0)}"+
".zl-oben{font-size:13px;font-weight:600;color:var(--muted,#4A584F)}"+
".zl-haupt{font-size:var(--zl-schrift,16px);line-height:var(--zl-zeile,1.45);overflow-wrap:anywhere}"+
".zl>li.an .zl-marke{box-shadow:0 0 0 2px var(--zl-grund,var(--bg,#DCE3DD)),0 0 0 5px var(--zl-auswahl,currentColor)}"+
".zl>li.an .zl-haupt{font-weight:600}";

function eintrag(o){
  var Z=window.AlbumZeichnen,s=Z.symbol(o.symbol,14,o.strich||2.4),li=document.createElement("li");
  var marke=s?'<span class="zl-marke">'+s+"</span>":
    o.punkt==="marke"?'<span class="zl-marke"><span class="zl-pkt"></span></span>':'<span class="zl-marke klein"></span>';
  var oben=o.oben?'<span class="zl-oben">'+Z.esc(o.oben)+"</span>":"",
      text=o.text?'<span class="zl-haupt">'+Z.esc(o.text)+"</span>":"";
  li.innerHTML=marke+'<div class="zl-text">'+oben+text+"</div>"+(o.rechts||"");
  return li;
}

window.AlbumZeitleiste={CSS:CSS,eintrag:eintrag};
})();
