// Runs the package of the game in Lua (WebAssembly) against emu/host.lua. No DOM here: the same file works in Node for tests/test_web.py.
(function (root) {
  const utf = new TextDecoder(), bytes = new TextEncoder();

  // RFC 1950/1951. The game asks for unpacked bytes at once, and the browser's own DecompressionStream only answers later.
  const LEN = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258];
  const LEN_X = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  const DIST = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577];
  const DIST_X = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
  const ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];
  function tree(lens) {
    const count = new Uint16Array(16), at = new Uint16Array(16), sym = new Uint16Array(lens.length);
    for (const l of lens) count[l]++;
    count[0] = 0;
    for (let i = 1; i < 16; i++) at[i] = at[i - 1] + count[i - 1];
    lens.forEach((l, s) => { if (l) sym[at[l]++] = s; });
    return { count, sym };
  }
  let fixed;
  function inflate(src) {
    let pos = 2, hold = 0, have = 0, out = new Uint8Array(Math.max(1024, src.length * 6)), n = 0;
    const bits = k => { while (have < k) { hold |= src[pos++] << have; have += 8; } const v = hold & (1 << k) - 1; hold >>>= k; have -= k; return v; };
    const symbol = t => { let code = 0, first = 0, i = 0; for (let l = 1; l < 16; l++) { code |= bits(1); const c = t.count[l]; if (code - c < first) return t.sym[i + code - first]; i += c; first = first + c << 1; code <<= 1; } throw Error('broken data'); };
    const room = k => { if (n + k > out.length) { const b = new Uint8Array(Math.max(out.length * 2, n + k)); b.set(out); out = b; } };
    for (let last = 0; !last;) {
      last = bits(1);
      const type = bits(2);
      if (type === 0) {
        hold = have = 0;
        const k = src[pos] | src[pos + 1] << 8; pos += 4;
        room(k); out.set(src.subarray(pos, pos + k), n); n += k; pos += k;
        continue;
      }
      let lit, dist;
      if (type === 1) {
        fixed = fixed || [tree(Array.from({ length: 288 }, (_, i) => i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8)), tree(Array(30).fill(5))];
        [lit, dist] = fixed;
      } else {
        const a = bits(5) + 257, b = bits(5) + 1, c = bits(4) + 4, l = Array(19).fill(0), all = [];
        for (let i = 0; i < c; i++) l[ORDER[i]] = bits(3);
        const t = tree(l);
        while (all.length < a + b) {
          const s = symbol(t);
          if (s < 16) all.push(s);
          else { const v = s === 16 ? all[all.length - 1] : 0; for (let r = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); r--;) all.push(v); }
        }
        lit = tree(all.slice(0, a)); dist = tree(all.slice(a, a + b));
      }
      for (;;) {
        const s = symbol(lit);
        if (s < 256) { room(1); out[n++] = s; continue; }
        if (s === 256) break;
        const k = LEN[s - 257] + bits(LEN_X[s - 257]), d = symbol(dist), back = DIST[d] + bits(DIST_X[d]);
        room(k); for (let i = 0; i < k; i++, n++) out[n] = out[n - back];
      }
    }
    return out.subarray(0, n);
  }
  const B64 = new Uint8Array(256); [...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'].forEach((c, i) => { B64[c.charCodeAt(0)] = i; });
  function unbase64(s) {
    let n = s.length; while (n && s[n - 1] === 61) n--;
    const out = new Uint8Array(n * 3 >> 2);
    for (let i = 0, o = 0; i < n; i += 4) {
      const v = B64[s[i]] << 18 | B64[s[i + 1]] << 12 | B64[s[i + 2]] << 6 | B64[s[i + 3]];
      out[o++] = v >> 16; if (o < out.length) out[o++] = v >> 8; if (o < out.length) out[o++] = v;
    }
    return out;
  }

  // o: lua (LuaWasm), host, web (sources), code {name: bytes}, data {name: bytes}, disk {get, put}, measure(px, text), layer(w, h), bits(id, bytes, y), save(text), saved, locale, seed
  function open(o) {
    const lua = o.lua, m = lua.module, L = lua.luaL_newstate();
    lua.luaL_openlibs(L);
    const cell = m._malloc(4);
    const read = i => {
      const t = lua.lua_type(L, i);
      if (t === 1) return !!lua.lua_toboolean(L, i);
      if (t === 3) return lua.lua_tonumberx(L, i, 0);
      if (t !== 4) return null;
      const p = m._lua_tolstring(L, i, cell), n = new DataView(m.HEAPU8.buffer).getUint32(cell, true);
      return m.HEAPU8.slice(p, p + n);
    };
    const push = v => {
      if (v === null || v === undefined) lua.lua_pushnil(L);
      else if (typeof v === 'boolean') lua.lua_pushboolean(L, v ? 1 : 0);
      else if (typeof v === 'number') Number.isInteger(v) ? lua.lua_pushinteger(L, BigInt(v)) : lua.lua_pushnumber(L, v);
      else {
        const b = typeof v === 'string' ? bytes.encode(v) : v, p = m._malloc(b.length || 1);
        m.HEAPU8.set(b, p); m._lua_pushlstring(L, p, b.length); m._free(p);
      }
    };
    const fail = () => { const e = read(-1); lua.lua_settop(L, 0); throw Error(e ? utf.decode(e) : 'an error in Lua'); };
    const chunk = (src, name) => {
      const b = bytes.encode(src), p = m._malloc(b.length);
      m.HEAPU8.set(b, p);
      const r = lua.luaL_loadbufferx(L, p, b.length, name, 't'); m._free(p);
      if (r) fail();
    };
    const T = b => utf.decode(b);
    const py = {
      host: () => o.host,
      measure: (px, s) => o.measure(px, T(s)),
      layer: (w, h) => o.layer(w, h),
      set_bits: (id, b, y) => { o.bits(id, b, y); },
      inflate, unbase64,
      file_size: n => { const d = o.data[T(n)]; return d ? d.length : null; },
      line: (n, at) => { const d = o.data[T(n)]; if (at >= d.length) return null; const e = d.indexOf(10, at); return d.subarray(at, e < 0 ? d.length : e); },
      code: n => o.code[T(n)],
      disk_get: n => o.disk.get(T(n)),
      disk_put: (n, s) => { o.disk.put(T(n), s && T(s)); },
      quote: s => JSON.stringify(T(s)),
      save: s => { if (s.length > 16384) return false; o.save(T(s)); return true; },
    };
    let broken = null;
    lua.lua_createtable(L, 0, 20);
    for (const k in py) {
      const f = m.addFunction(() => {
        try {
          const a = []; for (let i = 1, n = lua.lua_gettop(L); i <= n; i++) a.push(read(i));
          push(py[k](...a));
        } catch (e) { broken = broken || Error(k + ': ' + e.message); push(null); }
        return 1;
      }, 'ii');
      lua.lua_pushcclosure(L, f, 0); lua.lua_setfield(L, -2, k);
    }
    lua.lua_setglobal(L, 'py');
    chunk(o.web, '=web.lua');
    lua.lua_getglobal(L, 'py');
    [480, 800, o.locale, o.seed, o.saved].forEach(push);
    if (lua.lua_pcallk(L, 6, 1, 0, 0, null)) fail();
    lua.lua_setglobal(L, 'W');
    const call = (name, ...a) => {
      lua.lua_getglobal(L, 'W'); lua.lua_getfield(L, -1, name); a.forEach(push);
      if (lua.lua_pcallk(L, a.length, 1, 0, 0, null)) fail();
      const r = read(-1); lua.lua_settop(L, 0);
      if (broken) { const e = broken; broken = null; throw e; }
      return r;
    };
    return {
      call,
      draw: () => T(call('draw')).split('\x1e').map(s => s.split('\x1f')),
      close: () => lua.lua_close(L),
    };
  }
  root.Peregon = { open, inflate };
})(typeof module === 'object' && module.exports ? module.exports : globalThis);
