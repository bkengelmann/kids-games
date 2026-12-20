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
  window.KidsKit={fill:fill,icon:ICON};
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
