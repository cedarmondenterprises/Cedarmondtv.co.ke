(() => {
  const copy = document.querySelector('#copy-link');
  const status = document.querySelector('#share-status');
  copy?.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(location.href); status.textContent = 'Link copied.'; }
    catch { status.textContent = 'Copy the address from your browser.'; }
  });
  const save = document.querySelector('#save-story');
  if (save) {
    const key = 'cedarmond-saved-' + save.dataset.slug;
    try {
      const refresh = () => { const saved = localStorage.getItem(key) === '1'; save.setAttribute('aria-pressed', String(saved)); save.querySelector('.save-label').textContent = saved ? 'Saved ✓' : 'Save story'; };
      refresh(); save.addEventListener('click', () => { try { localStorage.getItem(key) === '1' ? localStorage.removeItem(key) : localStorage.setItem(key, '1'); refresh(); } catch { status.textContent = 'Saving is unavailable in this browser.'; } });
    } catch { save.hidden = true; }
  }
  const progress = document.querySelector('.reading-progress');
  if (progress) { const update = () => { const total = document.documentElement.scrollHeight - innerHeight; progress.style.width = (total > 0 ? Math.min(100, scrollY / total * 100) : 100) + '%'; }; addEventListener('scroll', update, {passive:true}); update(); }
  const banner=document.querySelector('#consent-banner');
  if(banner && !localStorage.getItem('cedarmond-consent')) banner.hidden=false;
  const setConsent=v=>{try{localStorage.setItem('cedarmond-consent',v)}catch{} banner.hidden=true;fetch('/consent-stat/',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded','X-CSRFToken':document.cookie.match(/csrftoken=([^;]+)/)?.[1]||''},body:'choice='+v,keepalive:true}).catch(()=>{});};
  document.querySelector('#consent-accept')?.addEventListener('click',()=>setConsent('accepted'));
  document.querySelector('#consent-reject')?.addEventListener('click',()=>setConsent('rejected'));
  const burger=document.querySelector('.hamburger'),drawer=document.querySelector('#site-drawer'),backdrop=document.querySelector('.drawer-backdrop'),closeBtn=document.querySelector('.drawer-close');
  if(burger&&drawer){
    const focusables=()=>[...drawer.querySelectorAll('a,button')];
    const open=()=>{drawer.classList.add('open');drawer.setAttribute('aria-hidden','false');burger.setAttribute('aria-expanded','true');backdrop.hidden=false;document.body.classList.add('drawer-open');closeBtn.focus();};
    const close=()=>{drawer.classList.remove('open');drawer.setAttribute('aria-hidden','true');burger.setAttribute('aria-expanded','false');backdrop.hidden=true;document.body.classList.remove('drawer-open');burger.focus();};
    burger.addEventListener('click',open);closeBtn.addEventListener('click',close);backdrop.addEventListener('click',close);
    addEventListener('keydown',e=>{if(!drawer.classList.contains('open'))return;if(e.key==='Escape')close();if(e.key==='Tab'){const f=focusables(),first=f[0],last=f[f.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}});
  }
})();
