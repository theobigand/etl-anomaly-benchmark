/* Presenter engine: step-driven state, no libraries. State is a pure function of (slide, step), so
   backward navigation, replay and hash links are deterministic. Modes: live, static (reduced motion or ?static),
   print (?print: final state of every slide plus selected sequence frames). */
(function () {
  var q = new URLSearchParams(location.search), body = document.body;
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var mode = q.has('print') ? 'print' : (q.has('step') ? 'live' : (q.has('static') || reduce ? 'static' : 'live'));
  body.classList.add('js');
  if (mode !== 'live' || q.has('s')) body.classList.add('static');
  var stage = document.getElementById('stage');
  var slides = [].slice.call(stage.querySelectorAll('.slide'));
  var N = slides.length, cur = 0, step = 0, timer = null, name = document.title;
  function max(s) { return +s.dataset.steps || 0; }
  function min(s) { return s.hasAttribute('data-intro') ? 1 : 0; }
  function pick(map, st) { var best = null; map.split(';').forEach(function (kv) { var i = kv.indexOf(':'), k = +kv.slice(0, i); if (k <= st) best = kv.slice(i + 1); }); return best; }
  function apply(s, st) {
    s.querySelectorAll('[data-s],[data-u]').forEach(function (e) {
      var a = e.dataset.s === undefined ? 0 : +e.dataset.s, u = e.dataset.u === undefined ? 1e9 : +e.dataset.u;
      e.classList.toggle('on', st >= a && st < u);
    });
    s.querySelectorAll('[data-hl]').forEach(function (e) { e.classList.toggle('on', st >= +e.dataset.hl); });
    s.querySelectorAll('[data-tr]').forEach(function (e) {
      var p = pick(e.dataset.tr, st); if (p === null) p = e.dataset.tr.split(';')[0].split(':')[1];
      var xy = p.split(','); e.style.transform = 'translate(' + xy[0] + 'px,' + xy[1] + 'px)';
    });
    s.querySelectorAll('[data-txt]').forEach(function (e) { var p = pick(e.dataset.txt, st); if (p !== null) e.textContent = p; });
    s.dataset.step = st;
  }
  function label() { var s = slides[cur]; return (s.dataset.num || (cur + 1)) + '  ' + (max(s) ? 'step ' + step + '/' + max(s) : 'static'); }
  function show() {
    slides.forEach(function (s, i) { s.classList.toggle('cur', i === cur); });
    var s = slides[cur];
    apply(s, mode === 'live' ? step : max(s));
    var np = document.getElementById('np'), a = s.querySelector('aside.notes');
    if (np) np.innerHTML = a ? a.innerHTML : '';
    var pos = document.getElementById('pos'); if (pos) pos.textContent = label();
    var h = '#' + (cur + 1) + (mode === 'live' && max(s) ? '.' + step : '');
    if (location.hash !== h) history.replaceState(null, '', h);
    document.title = name + ' · ' + (s.dataset.num || '');
  }
  function stop() { if (timer) { clearTimeout(timer); timer = null; } }
  function go(i, st) {
    stop(); cur = Math.max(0, Math.min(N - 1, i)); var s = slides[cur], m = min(s);
    var want = Math.max(0, Math.min(max(s), st || 0));
    if (mode === 'live' && want < m) { step = 0; show(); var tgt = cur; setTimeout(function () { if (cur === tgt && step === 0) { step = m; show(); } }, 90); return; }
    step = want; show();
  }
  var path = q.get('path');
  function move(d) { for (var i = cur + d; i >= 0 && i < N; i += d) if (!path || (' ' + slides[i].dataset.paths + ' ').indexOf(' ' + path + ' ') >= 0) return i; return cur; }
  function next() { stop(); if (mode !== 'live') return go(move(1), 0); if (step < max(slides[cur])) { step++; show(); } else if (move(1) !== cur) go(move(1), 0); }
  function prev() { stop(); if (mode !== 'live') return go(move(-1), 0); if (step > min(slides[cur])) { step--; show(); } else if (move(-1) !== cur) go(move(-1), max(slides[move(-1)])); }
  function reset() { stop(); step = min(slides[cur]); show(); }
  function replay() { stop(); if (mode !== 'live') return; step = 0; show(); var m = max(slides[cur]); if (!m) return;
    (function tick() { timer = setTimeout(function () { if (step < m) { step++; show(); tick(); } else timer = null; }, step === 0 ? 300 : 900); })(); }
  function fit() { var s = Math.min(innerWidth / 1600, innerHeight / 900); stage.style.transform = 'translate(-50%,-50%) scale(' + s + ')'; }
  function fullscreen() { if (document.fullscreenElement) document.exitFullscreen(); else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(function () {}); }
  function toggle(c) { body.classList.toggle(c); return body.classList.contains(c); }
  function overview(on) {
    var ov = document.getElementById('ov');
    if (on === undefined) on = !body.classList.contains('ovw');
    body.classList.toggle('ovw', on);
    if (!on) return;
    var g = ov.querySelector('.grid'); g.innerHTML = '';
    var w = Math.max(300, Math.floor((innerWidth - 56 - 18 * 3) / 4));
    g.style.gridTemplateColumns = 'repeat(auto-fill,minmax(' + w + 'px,1fr))';
    slides.forEach(function (s, i) {
      var b = document.createElement('button'); b.className = 'ov-item' + (i === cur ? ' cur' : ''); b.style.setProperty('--w', w + 'px');
      b.setAttribute('aria-label', 'Slide ' + (s.dataset.num || i + 1) + ': ' + (s.dataset.title || ''));
      var inner = document.createElement('div'); inner.className = 'inner'; inner.style.transform = 'scale(' + (w / 1600) + ')';
      var c = s.cloneNode(true); c.classList.add('cur'); c.removeAttribute('id'); inner.appendChild(c); b.appendChild(inner);
      apply(c, max(s));
      var n = document.createElement('span'); n.className = 'num'; n.textContent = s.dataset.num || i + 1; b.appendChild(n);
      b.addEventListener('click', function () { overview(false); go(i, 0); });
      g.appendChild(b);
    });
    var c = g.querySelector('.cur'); if (c) { c.focus(); }
  }
  function gotoOpen() {
    body.classList.add('goto'); var inp = document.getElementById('gin'); inp.value = ''; inp.focus();
  }
  function gotoDo(v) {
    body.classList.remove('goto'); document.getElementById('gin').blur(); v = (v || '').trim().toLowerCase(); if (!v) return;
    var i = -1; if (/^\d+$/.test(v)) i = +v - 1; else slides.forEach(function (s, k) { if ((s.dataset.num || '').toLowerCase().replace(/\s.*/, '') === v) i = k; });
    if (i >= 0 && i < N) go(i, 0);
  }
  function hash() {
    var m = /^#(\d+)(?:\.(\d+))?$/.exec(location.hash); if (!m) return false;
    go(+m[1] - 1, +(m[2] || 0)); return true;
  }
  var barT; function barShow() { body.classList.add('bar'); clearTimeout(barT); barT = setTimeout(function () { body.classList.remove('bar'); }, 2500); }
  addEventListener('mousemove', barShow);
  addEventListener('resize', fit);
  addEventListener('hashchange', hash);
  addEventListener('keydown', function (e) {
    if (e.target && e.target.id === 'gin') { if (e.key === 'Enter') gotoDo(e.target.value); if (e.key === 'Escape') { body.classList.remove('goto'); e.target.blur(); } return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var k = e.key;
    if (body.classList.contains('ovw')) { if (k === 'Escape' || k === 'o' || k === 'O') overview(false); return; }
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === ' ' || k === 'Enter') { e.preventDefault(); next(); }
    else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'Backspace') { e.preventDefault(); prev(); }
    else if (k === 'PageDown') { e.preventDefault(); go(move(1), 0); }
    else if (k === 'PageUp') { e.preventDefault(); go(move(-1), max(slides[move(-1)])); }
    else if (k === 'Home') go(0, 0);
    else if (k === 'End') go(N - 1, max(slides[N - 1]));
    else if (k === 'r' || k === 'R') replay();
    else if (k === 'x' || k === 'X') reset();
    else if (k === 'o' || k === 'O') overview();
    else if (k === 'n' || k === 'N') toggle('notes');
    else if (k === 'f' || k === 'F') fullscreen();
    else if (k === 'g' || k === 'G') { e.preventDefault(); gotoOpen(); }
    else if (k === '?') toggle('help');
    else if (k === 'Escape') { body.classList.remove('help', 'goto', 'notes'); }
  });
  [].forEach.call(document.querySelectorAll('#bar [data-act]'), function (b) {
    b.addEventListener('click', function () { ({ prev: prev, next: next, replay: replay, reset: reset, overview: overview, notes: function () { toggle('notes'); }, full: fullscreen, go: gotoOpen })[b.dataset.act](); b.blur(); });
  });
  function buildPrint() {
    slides.slice().forEach(function (s) {
      apply(s, max(s)); s.classList.add('cur');
      var fr = (s.dataset.frames || '').split(',').filter(Boolean), after = s;
      fr.forEach(function (f) {
        var c = s.cloneNode(true); c.removeAttribute('id'); c.dataset.frame = f;
        apply(c, +f);
        var t = document.createElement('div'); t.className = 'frame-tag'; t.textContent = 'Sequence frame: step ' + f + ' of ' + max(s); c.appendChild(t);
        after.parentNode.insertBefore(c, after.nextSibling); after = c;
      });
    });
  }
  window.deck = { go: go, next: next, prev: prev, reset: reset, replay: replay, overview: overview, state: function () { return { cur: cur, step: step, max: max(slides[cur]), mode: mode, n: N }; }, apply: apply, slides: slides };
  if (mode === 'print') { body.classList.add('print'); buildPrint(); return; }
  fit();
  if (q.has('s')) { body.classList.add('shot'); cur = Math.max(0, Math.min(N - 1, +q.get('s') - 1)); step = q.has('step') ? +q.get('step') : max(slides[cur]); show(); stage.style.transform = 'translate(-50%,-50%)'; return; }
  if (!hash()) show();
  barShow();
})();
