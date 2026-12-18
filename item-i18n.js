(function(){
var LC=["zh-Hans","zh-Hant","en","ja","ko","ms","vi","fr","es","de"];
function pick(){
  var q=(location.search.match(/[?&]lang=([^&]+)/)||[])[1];
  if(q&&LC.indexOf(q)>-1)return q;
  try{var s=localStorage.getItem("lang");if(s&&LC.indexOf(s)>-1)return s}catch(e){}
  return "en";
}
var L=pick();
if(L!=="en")document.documentElement.lang=L;
var src=document.querySelector("script[src$='item-i18n.js']");
var id=src&&src.getAttribute("data-item")||"";
var base=(src&&src.getAttribute("src")||"").replace(/item-i18n\.js$/,"")||"./";
fetch(base+"data/item-i18n.json").then(function(r){return r.json()}).then(function(D){
  var ui=(D.ui&&D.ui[L])||(D.ui&&D.ui.en)||{};
  function set(sel,val){if(!val)return;document.querySelectorAll(sel).forEach(function(n){n.textContent=val})}
  set('a[data-i="home"]',ui.home);set('a[data-i="digests"]',ui.digests);
  if(!id||!D.items||!D.items[id])return;
  var it=D.items[id], loc=it[L]||{}, en=it.en||{};
  var title=loc.title||en.title||"";
  var sum=loc.sum||"";
  if(title){set('h1[data-i="title"]',title);set('[data-i="crumb"]',title);}
  if(sum){var s=document.querySelector('[data-i="sum"],[data-i="no_en"]');if(s){s.setAttribute("data-i","sum");s.textContent=sum;}}
  else if(L!=="en"&&ui.no_en){set('[data-i="no_en"]',ui.no_en)}
  set('a[data-i="orig"]',ui.orig);set('a[data-i="disc"]',ui.disc);
  var ch=it.label||"";
  if(ui.more)set("h2[data-i=more]",ui.more.replace("{ch}",ch));
  if(ui.listed){
    var extra=(sum||title)&&(ui.src_note?(" "+ui.src_note):"");
    set("p.lede[data-i=listed]",ui.listed.replace("{ch}",ch).replace("{src}",it.src||"")+extra);
  }
  if(title){document.title=title+" — "+ch+" | OPC Radar";
    var m=document.querySelector('meta[name="description"]');if(m&&(sum||m.content))m.setAttribute("content",sum||m.content)}
}).catch(function(){});
})();
