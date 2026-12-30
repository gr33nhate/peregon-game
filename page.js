// The page: loads the package, draws the frames into a canvas, passes touches and keys to the game.
(async () => {
  const $ = id => document.getElementById(id), W = 480, H = 800;
  const canvas = $('screen'), cover = $('cover'), say = $('say'), bar = $('bar'), again = $('again');
  const g = canvas.getContext('2d', { willReadFrequently: true });
  const FONT = 'Arial, "Liberation Sans", Roboto, "Helvetica Neue", "PingFang SC", "Noto Sans SC", "Microsoft YaHei", sans-serif';
  const KEEP = 'peregon:';
  const store = {
    get(k) { try { return localStorage.getItem(KEEP + k); } catch { return null; } },
    put(k, v) { try { v === null || v === undefined ? localStorage.removeItem(KEEP + k) : localStorage.setItem(KEEP + k, v); } catch (e) { console.warn('the save is not kept:', e.message); } },
  };
  const show = (text, button) => { say.textContent = text; bar.hidden = !!button; bar.style.display = button ? 'none' : ''; again.hidden = !button; if (button) again.textContent = button; cover.hidden = false; };

  let game = null, layers = [], pack, lua, last = 0;
  const widths = new Map();
  function measure(px, s) {
    const k = px + '|' + s; let w = widths.get(k);
    if (w === undefined) { g.font = px + 'px ' + FONT; w = Math.ceil(g.measureText(s).width); if (widths.size > 4000) widths.clear(); widths.set(k, w); }
    return w;
  }
  function layer(w, h) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    layers.push({ c, g: c.getContext('2d'), w }); return layers.length;
  }
  function bits(id, b, y) {
    const l = layers[id - 1], row = l.w + 7 >> 3, h = b.length / row, im = l.g.createImageData(l.w, h), px = new Uint32Array(im.data.buffer);
    for (let j = 0, at = 0; j < h; j++) for (let x = 0; x < l.w; x++) px[at++] = b[j * row + (x >> 3)] & 128 >> (x & 7) ? 0xFF000000 : 0xFFFFFFFF;
    l.g.putImageData(im, 0, y);
  }
  const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5], screens = {};
  function screen(kind, dens, c) { // a repeated tile of dots or slanting lines, as in emu/emu.py
    const key = kind + dens + (c >= 8);
    if (!screens[key]) {
      const t = document.createElement('canvas'), q = t.getContext('2d'); t.width = t.height = 8; q.fillStyle = ink(c);
      for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) if (kind === 'dot' ? BAYER[y % 4 * 4 + x % 4] * 100 < dens * 16 : (x + y) % 8 * 100 < dens * 8) q.fillRect(x, y, 1, 1);
      screens[key] = g.createPattern(t, 'repeat');
    }
    return screens[key];
  }
  const ink = c => +c >= 8 ? '#000' : '#fff';
  function draw() {
    g.imageSmoothingEnabled = false; g.textBaseline = 'alphabetic';
    for (const o of game.draw()) {
      const [k, ...t] = o, n = t.map(Number);
      if (k === 'clear') { g.fillStyle = ink(t[0]); g.fillRect(0, 0, W, H); }
      else if (k === 'rect') {
        const [x, y, w, h, c, fill, line, r] = n;
        if (w <= 0 || h <= 0) continue;
        const inset = fill ? 0 : line / 2; g.beginPath();
        if (r) g.roundRect(x + inset, y + inset, w - inset * 2, h - inset * 2, Math.max(0, Math.min(r, w >> 1, h >> 1) - inset)); else g.rect(x + inset, y + inset, w - inset * 2, h - inset * 2);
        if (fill) { g.fillStyle = ink(c); g.fill(); } else { g.strokeStyle = ink(c); g.lineWidth = line; g.stroke(); }
      } else if (k === 'circle') { g.fillStyle = ink(n[3]); g.beginPath(); g.arc(n[0], n[1], n[2], 0, 7); g.fill(); }
      else if (k === 'polygon') { g.fillStyle = ink(n[0]); g.beginPath(); for (let i = 1; i < n.length; i += 2) g.lineTo(n[i], n[i + 1]); g.closePath(); g.fill(); }
      else if (k === 'text') {
        const [x, y, px, c, bold] = n; g.font = px + 'px ' + FONT; g.fillStyle = ink(c);
        const line = y + Math.floor(px * 13 / 20) + Math.round(px * .36);
        for (let i = 0; i <= bold; i++) g.fillText(t[5], x + i, line);
      } else if (k === 'image') {
        const [i, x, y, sx, sy, sw, sh, w, h, inv] = n; g.drawImage(layers[i - 1].c, sx, sy, sw, sh, x, y, w, h);
        if (inv) { g.globalCompositeOperation = 'difference'; g.fillStyle = '#fff'; g.fillRect(x, y, w, h); g.globalCompositeOperation = 'source-over'; }
      } else if (k === 'pattern') { const [x, y, w, h, , dens, c] = n; g.save(); g.translate(0, 0); g.fillStyle = screen(t[4], dens, c); g.fillRect(x, y, w, h); g.restore(); }
    }
    const im = g.getImageData(0, 0, W, H), px = new Uint32Array(im.data.buffer); // the paper knows only black and white
    for (let i = 0; i < px.length; i++) px[i] = (px[i] >> 8 & 255) > 127 ? 0xFFFFFFFF : 0xFF000000;
    g.putImageData(im, 0, 0);
  }
  function stop(text) { game = null; show(text, 'Открыть снова'); }
  function act(f) {
    if (!game) return;
    try { const r = f(game); if (!game.call('over')) draw(); else stop('Игра закрыта. Сохранение осталось в этом браузере.'); return r; }
    catch (e) { console.error(e); stop('Игра остановилась с ошибкой: ' + e.message.split('\n')[0]); }
  }
  function start() {
    layers = [];
    try {
      game = Peregon.open({ lua, ...pack, disk: store, measure, layer, bits, save: s => store.put('state', s), saved: store.get('state'), locale: (navigator.language || 'ru').slice(0, 2), seed: Date.now() / 1000 & 0x7FFFFFFF });
      game.call('start'); cover.hidden = true; last = performance.now(); act(() => 0);
    } catch (e) { console.error(e); stop('Игра не запустилась: ' + e.message.split('\n')[0]); }
  }
  again.onclick = start;
  function tick(now) {
    if (game) {
      const ms = Math.min(250, Math.round(now - last));
      if (ms > 0) { last = now; try { if (game.call('wait', ms)) act(() => 0); } catch (e) { console.error(e); stop('Игра остановилась с ошибкой: ' + e.message.split('\n')[0]); } }
    }
    requestAnimationFrame(tick);
  }

  // touches: one finger, the gesture is named when it is lifted, as on the reader
  let down = null;
  const at = e => { const r = canvas.getBoundingClientRect(); return [Math.max(0, Math.min(W - 1, Math.floor((e.clientX - r.left) * W / r.width))), Math.max(0, Math.min(H - 1, Math.floor((e.clientY - r.top) * H / r.height)))]; };
  canvas.addEventListener('pointerdown', e => { if (down || e.button) return; const [x, y] = at(e); down = { id: e.pointerId, x, y }; canvas.setPointerCapture(e.pointerId); if (game) act(q => q.call('pointer', 'down', x, y, x, y, null)); });
  canvas.addEventListener('pointerup', e => {
    if (!down || e.pointerId !== down.id) return;
    const [x, y] = at(e), a = down, dx = x - a.x, dy = y - a.y; down = null;
    const far = Math.max(Math.abs(dx), Math.abs(dy)) > 48;
    act(q => q.call('pointer', 'up', x, y, a.x, a.y, !far ? 'tap' : Math.abs(dx) > Math.abs(dy) ? dx < 0 ? 'swipe_left' : 'swipe_right' : dy < 0 ? 'swipe_up' : 'swipe_down'));
  });
  canvas.addEventListener('pointercancel', () => { down = null; });
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  const key = (k, extra) => { if (act(q => q.call('key', k, !!extra)) === false && k === 'back' && game) { game.call('leave'); stop('Игра закрыта. Сохранение осталось в этом браузере.'); } };
  $('prev').onclick = () => key('up'); $('next').onclick = () => key('down'); $('home').onclick = () => key('back');
  const KEYS = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right', Enter: 'ok', Escape: 'back', Backspace: 'back' };
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || !game) return;
    if (e.target.tagName === 'BUTTON' && (e.key === 'Enter' || e.key === ' ')) return;
    if (e.key === ' ') { e.preventDefault(); if (!e.repeat) act(q => q.call('press', 'fire')); return; }
    const k = KEYS[e.key]; if (!k) return;
    e.preventDefault(); if (!e.repeat) key(k, true);
  });
  addEventListener('pagehide', () => { if (game) try { game.call('leave'); } catch (e) { console.error(e); } });

  try {
    const man = await (await fetch('game.json', { cache: 'no-cache' })).json();
    let got = 0; const all = Object.values(man.data).reduce((a, b) => a + b, 0), data = {}, code = {}, enc = new TextEncoder();
    const engine = wasmoon.LuaWasm.initialize('glue.wasm');
    for (const k in man.code) code[k] = enc.encode(man.code[k]);
    await Promise.all(Object.keys(man.data).map(async n => {
      const r = await fetch(`data/${n}?v=${man.version}`); if (!r.ok) throw Error(`${n}: ${r.status}`);
      data[n] = new Uint8Array(await r.arrayBuffer()); got += data[n].length; bar.value = got / all;
    }));
    lua = await engine; pack = { host: man.host, web: man.web, code, data };
    start(); requestAnimationFrame(tick);
  } catch (e) { console.error(e); show('Не удалось загрузить игру. Проверь сеть и обнови страницу.', 'Обновить'); again.onclick = () => location.reload(); }
})();
