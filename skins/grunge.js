/* Cybergrunge: its own script (theme.js skinJs), loaded the first time the theme is on. The sheet is printed by
   skins/grunge.css; this only fills in the figures a stylesheet cannot know, as custom properties on <html> that the
   stylesheet prints (in pseudo-elements, so none of it is the page's content):
     --gr-dl   the date under each plate's label                      06.12.26
     --gr-dk   Home's data block, the keys                            WK / 06/12 / 2026
     --gr-dv   and the values                                         B / SUN / 22:41
     --gr-nd   the date up the edge of Home's Now card                 06 12
     --gr-b1 … --gr-b5   the week's five days as bars: a day done is solid, today is red as far as the day has run
               (midnight to midnight), a day to come is an open bar
   The week's letter is read from the line the page itself writes under the greeting ("… · Week B"); with none there
   (a holiday, signed out) it is a dash. No requests, nothing moves: the time is rewritten once a minute. Without this
   script the sheet prints its own fixed figures instead. It watches html[data-skin] (tt:look) and takes all of it away
   again when another theme is picked. */
(() => {
  'use strict';
  const root = document.documentElement;
  const PROPS = ['--gr-dl', '--gr-dk', '--gr-dv', '--gr-nd', '--gr-b1', '--gr-b2', '--gr-b3', '--gr-b4', '--gr-b5'];
  const DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
  const p2 = n => String(n).padStart(2, '0');
  const str = lines => '"' + lines.map(s => String(s).replace(/[^\w /.:\u2013-]/g, '')).join('\\A ') + '"';     // a CSS string, a line each
  let on = false, timer = 0, mo = null;

  function paint(){
    if (!on) return;
    const d = new Date(), st = root.style;
    st.setProperty('--gr-dl', str(['', p2(d.getDate()) + '.' + p2(d.getMonth() + 1) + '.' + p2(d.getFullYear() % 100)]));
    if (root.getAttribute('data-pg') !== 'home') return;
    const sub = document.getElementById('hubsub');
    const wk = sub ? /\bWeek\s+([A-Z])\b/.exec(sub.dataset.full || sub.textContent || '') : null;
    st.setProperty('--gr-dk', str(['WK', p2(d.getDate()) + '/' + p2(d.getMonth() + 1), d.getFullYear()]));
    st.setProperty('--gr-dv', str([wk ? wk[1] : '\u2013', DAYS[d.getDay()], p2(d.getHours()) + ':' + p2(d.getMinutes())]));
    st.setProperty('--gr-nd', str([p2(d.getDate()) + ' ' + p2(d.getMonth() + 1)]));
    const day = d.getDay(), run = Math.round((d.getHours() * 60 + d.getMinutes()) / 14.4);            // Monday is 1; today, in hundredths
    for (let i = 1; i <= 5; i++){
      st.setProperty('--gr-b' + i,
        day === 6 || (day >= 1 && i < day) ? 'linear-gradient(var(--text),var(--text))'
        : i === day ? 'linear-gradient(90deg,var(--gr-red) 0 ' + run + '%,transparent ' + run + '%)'
        : 'linear-gradient(var(--text) 0 1px,transparent 1px calc(100% - 1px),var(--text) calc(100% - 1px))');
    }
  }
  function tick(){ clearTimeout(timer); if (!on) return; paint(); timer = setTimeout(tick, 60000 - Date.now() % 60000 + 50); }
  function start(){
    on = true;
    const sub = document.getElementById('hubsub');                 // the page writes the week in after its data arrives
    if (sub && window.MutationObserver){ mo = new MutationObserver(paint); mo.observe(sub, { childList:true, characterData:true, subtree:true, attributes:true, attributeFilter:['data-full'] }); }
    tick();
  }
  function stop(){
    on = false; clearTimeout(timer); if (mo){ mo.disconnect(); mo = null; }
    PROPS.forEach(p => root.style.removeProperty(p));
  }
  function look(){
    const want = root.getAttribute('data-skin') === 'grunge';
    if (want === on) return;
    if (want) start(); else stop();
  }
  function go(){ addEventListener('tt:look', look); look(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go, { once:true }); else go();
})();
