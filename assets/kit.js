/* Shared helper for the kids' games: stops double-tap and pinch zoom, remembers the last game played,
   and fills any .kk-home link with the "all games" icon. */
(function(){
  "use strict";
  var ICON='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round" aria-hidden="true">'+
    '<rect x="3.5" y="3.5" width="7" height="7" rx="2" fill="#f3b21b"/><rect x="13.5" y="3.5" width="7" height="7" rx="2" fill="#5bb84e"/>'+
    '<rect x="3.5" y="13.5" width="7" height="7" rx="2" fill="#3e86e0"/><rect x="13.5" y="13.5" width="7" height="7" rx="2" fill="#e8478f"/></svg>';
  function fill(root){
    (root||document).querySelectorAll('.kk-home:not([data-kk])').forEach(function(a){
      a.setAttribute('data-kk','1');a.innerHTML=ICON;
      if(!a.getAttribute('aria-label'))a.setAttribute('aria-label','All games');
      if(a.tagName==='A'&&!a.getAttribute('href'))a.setAttribute('href','../index.html');
      a.addEventListener('pointerdown',function(e){e.stopPropagation();});
    });
  }

  /* ---------- game voice: one choice, saved on this phone, used by every game ---------- */
  var VKEY='kidsGames.voice';
  // Apple's joke voices (singing, bubbles, robots) make words hard to follow, so they are left out
  var NOVELTY=/albert|bad news|bahh|bells|boing|bubbles|cellos|good news|jester|organ|superstar|trinoids|whisper|wobble|zarvox|deranged|hysterical|pipe organ|fred|junior|ralph|kathy/i;
  // warm, clear voices first; better quality versions first
  var PREF=['Samantha','Ava','Allison','Susan','Zoe','Nicky','Serena','Karen','Moira','Tessa','Google US English','Google UK English Female','Microsoft Aria','Microsoft Jenny','Zira'];
  var hasTTS=('speechSynthesis' in window);
  function englishVoices(){
    if(!hasTTS)return [];
    var vs=[];try{vs=speechSynthesis.getVoices()||[]}catch(e){}
    vs=vs.filter(function(v){return /^en([-_]|$)/i.test(v.lang)&&!NOVELTY.test(v.name)});
    var seen={};vs=vs.filter(function(v){if(seen[v.name])return false;seen[v.name]=1;return true});
    function rank(v){var i=PREF.findIndex(function(p){return v.name.indexOf(p)>=0});var r=i<0?99:i;
      if(/enhanced|premium|natural/i.test(v.name))r-=0.5;if(!/^en[-_]US/i.test(v.lang))r+=0.2;return r}
    return vs.sort(function(a,b){return rank(a)-rank(b)||a.name.localeCompare(b.name)});
  }
  function savedName(){try{return localStorage.getItem(VKEY)||''}catch(e){return ''}}
  function chosenVoice(){var vs=englishVoices();if(!vs.length)return null;var n=savedName();
    if(n){for(var i=0;i<vs.length;i++)if(vs[i].name===n)return vs[i];}
    return vs[0];}
  if(hasTTS){
    try{
      var origSpeak=speechSynthesis.speak.bind(speechSynthesis);
      speechSynthesis.speak=function(u){try{var v=chosenVoice();if(v&&u){u.voice=v;u.lang=v.lang}}catch(e){}return origSpeak(u)};
      speechSynthesis.getVoices();
    }catch(e){}
  }
  function sample(text){if(!hasTTS)return;try{speechSynthesis.cancel();var u=new SpeechSynthesisUtterance(text||"Hi! Let's play!");u.rate=.95;u.pitch=1.15;speechSynthesis.speak(u)}catch(e){}}
  function setVoice(name){try{if(name)localStorage.setItem(VKEY,name);else localStorage.removeItem(VKEY)}catch(e){}}
  function voiceLabel(v){var r=(v.lang||'').replace('_','-').split('-')[1]||'';var place={US:'American',GB:'British',AU:'Australian',IE:'Irish',ZA:'South African',IN:'Indian',CA:'Canadian',NZ:'New Zealand',SC:'Scottish'}[r.toUpperCase()]||'';
    return v.name.replace(/^(Google|Microsoft)\s+/,'').replace(/\s*\(.*$/,'').replace(/ Online$/,'').trim()+(place?' · '+place:'')+(/enhanced|premium/i.test(v.name)?' · best':'')}
  window.KidsKit={fill:fill,icon:ICON,voices:englishVoices,chosenVoice:chosenVoice,savedVoice:savedName,setVoice:setVoice,sample:sample,voiceLabel:voiceLabel,hasTTS:hasTTS};
  // remember which game was played last, for the game list
  try{
    var id=(location.pathname.split('/').pop()||'').replace(/\.html$/,'');
    if(id&&id!=='index')localStorage.setItem('kidsGames.last',JSON.stringify({id:id,t:Date.now()}));
  }catch(e){}
  
  // touch-action:manipulation in kit.css stops double-tap zoom; these stop the leftover zoom gestures
  document.addEventListener('dblclick',function(e){e.preventDefault();},{passive:false});
  document.addEventListener('gesturestart',function(e){e.preventDefault();},{passive:false});
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){fill();});else fill();
  new MutationObserver(function(){fill();}).observe(document.documentElement,{childList:true,subtree:true});
})();
