/* ── Format: Zahlen, Strecken, Dauer und Daten wie im Album (SPEC 4, KARTE.md 8.1) ──
   Gemeinsam für alle Components, die Rohwerte aus dem JSON anzeigen (ARCHITEKTUR.md 5). Das Gegenstück in
   Python sind datum_text und zeitraum_text in fotoalbum.py; beide prüft widgets/karte/pruefen.py gegeneinander.
   Muss vor den Components geladen werden, die es benutzen; auf fremden Seiten mit einbinden. */
(function(){
"use strict";
if(window.AlbumFormat)return;
var MONATE=["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"];

/* 2093 -> "2.093", (4.71, 1) -> "4,7"; negative Werte mit echtem Minus */
function zahl(v,st){var s=Math.abs(v).toFixed(st||0).split(".");s[0]=s[0].replace(/\B(?=(\d{3})+(?!\d))/g,".");return (v<0&&+s.join(".")?"−":"")+s.join(",")}
function km(m){return zahl(m/1000,1)+" km"}
function meter(h){return zahl(Math.round(h))+" m"}
function dauer(s){var mi=Math.round(s/60);return Math.floor(mi/60)+":"+("0"+mi%60).slice(-2)+" h"}
/* "2026-07-14" -> "14. Juli 2026" */
function datum(iso){var d=iso.split("-");return (+d[2])+". "+MONATE[+d[1]-1]+" "+d[0]}
/* Zeitraum verkürzt: "12. – 26. Juli 2026", "28. Juli – 3. August 2026" */
function zeitraum(a,b){
  if(!a||!b)return a?datum(a):b?datum(b):"";
  if(a>b){var t=a;a=b;b=t}
  if(a===b)return datum(a);
  var x=a.split("-"),y=b.split("-");
  if(x[0]===y[0]&&x[1]===y[1])return (+x[2])+". – "+datum(b);
  if(x[0]===y[0])return (+x[2])+". "+MONATE[+x[1]-1]+" – "+datum(b);
  return datum(a)+" – "+datum(b);
}

window.AlbumFormat={MONATE:MONATE,zahl:zahl,km:km,meter:meter,dauer:dauer,datum:datum,zeitraum:zeitraum};
})();
