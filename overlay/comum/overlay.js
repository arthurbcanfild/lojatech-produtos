/*
  Overlay para live - código comum das cenas.
  Tudo é configurado pela URL (veja README.md). Sem bibliotecas.
*/
(function () {
  'use strict';

  var Q = new URLSearchParams(location.search);
  function par(k, padrao) {
    var v = Q.get(k);
    if (v === null) return padrao;
    v = v.trim();
    return v === '' ? padrao : v;
  }

  /* ---------- cores ---------- */
  function hex(v, padrao) {
    if (!v) return padrao;
    v = String(v).replace(/^#/, '').trim();
    if (/^[0-9a-f]{3}$/i.test(v)) v = v.split('').map(function (c) { return c + c; }).join('');
    return /^[0-9a-f]{6}$/i.test(v) ? '#' + v.toLowerCase() : padrao;
  }
  function rgb(h) {
    var n = parseInt(h.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function mistura(a, b, t) {
    var x = rgb(a), y = rgb(b);
    return '#' + x.map(function (v, i) {
      var c = Math.round(v + (y[i] - v) * t);
      return ('0' + c.toString(16)).slice(-2);
    }).join('');
  }
  function luz(h) {
    var c = rgb(h).map(function (v) {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function textoSobre(h) { return luz(h) > 0.45 ? '#111111' : '#ffffff'; }

  /* ---------- tema, cores e formato ---------- */
  var TEMAS = {
    neon: { c2: '#7b5cff' },
    arcade: { c2: '#ffd23f' },
    minimal: { c2: '#2b2a33' }
  };
  var tema = String(par('tema', 'neon')).toLowerCase();
  if (!TEMAS[tema]) tema = 'neon';

  var c1 = hex(par('cor', ''), '#ff2e88');
  var c2 = hex(par('cor2', ''), TEMAS[tema].c2);

  var formato = String(par('formato', '')).toLowerCase();
  if (formato !== 'vertical' && formato !== 'horizontal') {
    formato = window.innerHeight > window.innerWidth ? 'vertical' : 'horizontal';
  }

  var raiz = document.documentElement;
  raiz.classList.add('tema-' + tema, 'f-' + formato);

  var v = {};
  v['--c1'] = c1;
  v['--c2'] = c2;
  v['--c1rgb'] = rgb(c1).join(',');
  v['--c2rgb'] = rgb(c2).join(',');
  v['--on1'] = textoSobre(c1);
  v['--on2'] = textoSobre(c2);
  if (tema === 'neon') {
    v['--bg'] = mistura('#07050f', c1, 0.08);
    v['--bg2'] = mistura('#07050f', c2, 0.16);
    v['--ink'] = '#ffffff';
    v['--ink2'] = 'rgba(255,255,255,.72)';
    v['--panel'] = 'rgba(10,8,22,.88)';
    v['--linha'] = 'rgba(255,255,255,.12)';
  } else if (tema === 'arcade') {
    v['--bg'] = mistura('#120a2e', c1, 0.06);
    v['--bg2'] = mistura('#120a2e', c2, 0.10);
    v['--ink'] = '#ffffff';
    v['--ink2'] = 'rgba(255,255,255,.75)';
    v['--panel'] = mistura('#1b1244', c1, 0.06);
    v['--linha'] = 'rgba(255,255,255,.14)';
  } else {
    v['--bg'] = '#f4f2ee';
    v['--bg2'] = mistura('#f4f2ee', c1, 0.10);
    v['--ink'] = '#141318';
    v['--ink2'] = 'rgba(20,19,24,.62)';
    v['--panel'] = 'rgba(255,255,255,.97)';
    v['--linha'] = 'rgba(20,19,24,.12)';
  }
  Object.keys(v).forEach(function (k) { raiz.style.setProperty(k, v[k]); });

  /* ---------- redes ---------- */
  var ICONES = {
    twitch: '<path d="M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-6l-4 3v-3H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/><path d="M10 8.5v4M15 8.5v4"/>',
    kick: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M9.5 7v10M9.5 12l5-5M9.5 12l5 5"/>',
    youtube: '<rect x="2.5" y="5" width="19" height="14" rx="4"/><path d="M10 9.2l5 2.8-5 2.8z" fill="currentColor"/>',
    tiktok: '<circle cx="8" cy="17" r="3"/><path d="M11 17V4c1 2.6 3.4 4.2 6.5 4.2"/>',
    insta: '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r="1.1" fill="currentColor" stroke="none"/>',
    x: '<path d="M5 4.5l14 15M19 4.5l-14 15"/>',
    discord: '<path d="M7.5 7h9A4.5 4.5 0 0 1 21 11.5v3a2.5 2.5 0 0 1-4.6 1.4L15 14H9l-1.4 1.9A2.5 2.5 0 0 1 3 14.5v-3A4.5 4.5 0 0 1 7.5 7z"/><circle cx="9" cy="10.8" r="1"/><circle cx="15" cy="10.8" r="1"/>',
    chat: '<path d="M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-7l-5 4v-4H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/><path d="M8 9h8M8 12.5h5"/>',
    pausa: '<path d="M9 6v12M15 6v12"/>'
  };
  function icone(id) {
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICONES[id] || '') + '</svg>';
  }

  var LISTA = [
    ['twitch', 'Twitch'], ['kick', 'Kick'], ['youtube', 'YouTube'], ['tiktok', 'TikTok'],
    ['insta', 'Instagram'], ['x', 'X'], ['discord', 'Discord']
  ];
  function arroba(val) {
    val = val.trim().replace(/^https?:\/\//i, '').replace(/^www\./i, '');
    if (/[\/.\s]/.test(val)) return val;
    return '@' + val.replace(/^@+/, '');
  }
  var redes = LISTA.filter(function (r) { return par(r[0], ''); }).map(function (r) {
    return { id: r[0], nome: r[1], arroba: arroba(par(r[0], '')) };
  });

  /* ---------- ajudantes de DOM ---------- */
  function el(tag, cls, texto) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (texto !== undefined && texto !== null) e.textContent = texto;
    return e;
  }
  function icEl(id, cls) {
    var s = el('span', cls || 'ic');
    s.innerHTML = icone(id);
    return s;
  }

  // Preenche [data-ov="nome"] etc. e esconde quando vazio.
  function preencher(mapa) {
    Object.keys(mapa).forEach(function (k) {
      document.querySelectorAll('[data-ov="' + k + '"]').forEach(function (e) {
        if (mapa[k]) e.textContent = mapa[k];
        else (e.closest('[data-some]') || e).classList.add('vazio');
      });
    });
  }

  // Tela cheia: desenha num quadro fixo (1920x1080 ou 1080x1920) e ajusta ao tamanho da fonte do OBS.
  function encaixar(quadro) {
    var W = formato === 'vertical' ? 1080 : 1920;
    var H = formato === 'vertical' ? 1920 : 1080;
    function f() {
      var s = Math.min(window.innerWidth / W, window.innerHeight / H);
      quadro.style.width = W + 'px';
      quadro.style.height = H + 'px';
      quadro.style.transform = 'translate(' + (window.innerWidth - W * s) / 2 + 'px,' + (window.innerHeight - H * s) / 2 + 'px) scale(' + s + ')';
    }
    f();
    window.addEventListener('resize', f);
  }

  // Fundo animado das telas cheias (as camadas aparecem conforme o tema, pelo CSS).
  function decor(alvo) {
    var partes = ['b1 blob', 'b2 blob', 'b3 blob', 'linhas', 'feixe', 'estrelas', 'sol', 'grade', 'circulo', 'pontos', 'scan'];
    partes.forEach(function (c) { alvo.appendChild(el('div', c)); });
  }

  // Contagem: ?minutos=5 ou ?hora=20:30. Devolve false quando não há contagem.
  function contagem(aoMudar) {
    var fim = null;
    var hora = par('hora', '');
    var m = /^(\d{1,2})[:h](\d{2})$/.exec(hora || '');
    if (m && +m[1] < 24 && +m[2] < 60) {
      var d = new Date();
      d.setHours(+m[1], +m[2], 0, 0);
      // Horário que já passou há mais de 12 h é o de amanhã (ex.: 00:30 configurado às 23:00).
      // Atraso curto (a live era 20:30 e são 20:40) continua mostrando que já vai começar.
      if (d.getTime() < Date.now() - 12 * 3600000) d.setDate(d.getDate() + 1);
      fim = d.getTime();
    } else {
      var min = parseFloat(String(par('minutos', '')).replace(',', '.'));
      if (min > 0) fim = Date.now() + Math.min(min, 600) * 60000;
    }
    if (fim === null) return false;
    function passo() {
      var r = Math.max(0, Math.ceil((fim - Date.now()) / 1000));
      aoMudar(r, formatar(r));
      if (r > 0) setTimeout(passo, 250);
    }
    passo();
    return true;
  }
  function formatar(r) {
    var h = Math.floor(r / 3600), mi = Math.floor((r % 3600) / 60), s = r % 60;
    var dd = function (n) { return (n < 10 ? '0' : '') + n; };
    return (h ? h + ':' + dd(mi) : dd(mi)) + ':' + dd(s);
  }

  // Lista de redes (telas cheias).
  function listaRedes(ul, cartoes) {
    redes.forEach(function (r, i) {
      var li = el('li', 'rede sobe');
      li.style.setProperty('--d', (0.5 + i * 0.09).toFixed(2) + 's');
      li.appendChild(icEl(r.id));
      if (cartoes) {
        var tx = el('span', 'tx');
        tx.appendChild(el('span', 'rn', r.nome));
        tx.appendChild(el('span', 'ra', r.arroba));
        li.appendChild(tx);
      } else {
        li.appendChild(el('span', 'ra', r.arroba));
      }
      ul.appendChild(li);
    });
    if (!redes.length) ul.classList.add('vazio');
    else if (ul.closest('.rodape')) reservarRodape(ul);
  }

  // Quando as redes do rodapé quebram em mais de uma linha (muitas redes ou @ longos),
  // o conteúdo do meio sobe o tanto que o rodapé cresceu, para não ficar por baixo dele.
  function reservarRodape(ul) {
    var conteudo = document.querySelector('.conteudo');
    if (!conteudo) return;
    function medir() {
      var item = ul.querySelector('.rede');
      if (!item) return;
      var extra = Math.max(0, ul.offsetHeight - item.offsetHeight);
      conteudo.style.setProperty('--extra', extra + 'px');
    }
    medir();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(medir);
    if (window.ResizeObserver) new ResizeObserver(medir).observe(ul);
  }

  /* ---------- moldura (câmera e chat) desenhada em SVG ---------- */
  var SVGNS = 'http://www.w3.org/2000/svg';
  function s(tag, attrs, pai) {
    var e = document.createElementNS(SVGNS, tag);
    Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (pai) pai.appendChild(e);
    return e;
  }
  function moldura(caixa) {
    function desenhar() {
      var W = caixa.clientWidth, H = caixa.clientHeight;
      if (!W || !H) return;
      var vmin = Math.min(window.innerWidth, window.innerHeight) / 100;
      var t = Math.max(4, Math.round(1.4 * vmin));
      var r = tema === 'arcade' ? 0 : Math.round((tema === 'neon' ? 3.2 : 2.6) * vmin);
      caixa.style.setProperty('--t', t + 'px');
      caixa.style.setProperty('--r', r + 'px');
      var velho = caixa.querySelector('svg.borda');
      if (velho) velho.remove();
      var svg = s('svg', { 'class': 'borda', width: W, height: H, viewBox: '0 0 ' + W + ' ' + H });
      var w = W - t, h = H - t;
      var P = 2 * (w + h) - (8 - 2 * Math.PI) * r;
      var base = { x: t / 2, y: t / 2, width: w, height: h, rx: r, ry: r, fill: 'none', 'stroke-width': t };

      if (tema === 'neon') {
        var defs = s('defs', {}, svg);
        var L = Math.round((W + H) / 2);
        var g = s('linearGradient', { id: 'gr', gradientUnits: 'userSpaceOnUse', x1: 0, y1: 0, x2: L, y2: 0, spreadMethod: 'repeat' }, defs);
        s('stop', { offset: 0, 'stop-color': c1 }, g);
        s('stop', { offset: 0.5, 'stop-color': c2 }, g);
        s('stop', { offset: 1, 'stop-color': c1 }, g);
        s('animateTransform', { attributeName: 'gradientTransform', type: 'translate', from: '0 0', to: L + ' 0', dur: '5s', repeatCount: 'indefinite' }, g);
        s('rect', Object.assign({}, base, { stroke: 'url(#gr)' }), svg);
        [0, P / 2].forEach(function (off) {
          var c = s('rect', Object.assign({}, base, {
            stroke: '#ffffff', 'stroke-width': Math.max(2, t * 0.55), 'stroke-linecap': 'round', opacity: 0.95,
            'stroke-dasharray': (P * 0.09) + ' ' + (P * 0.91)
          }), svg);
          s('animate', { attributeName: 'stroke-dashoffset', from: P + off, to: off, dur: '7s', repeatCount: 'indefinite' }, c);
        });
      } else if (tema === 'arcade') {
        s('rect', Object.assign({}, base, { stroke: c2 }), svg);
        var formiga = s('rect', Object.assign({}, base, {
          stroke: c1, 'stroke-dasharray': (t * 2) + ' ' + (t * 2)
        }), svg);
        s('animate', { attributeName: 'stroke-dashoffset', values: '0;' + (-t) + ';' + (-2 * t) + ';' + (-3 * t), dur: '0.8s', calcMode: 'discrete', repeatCount: 'indefinite' }, formiga);
        var q = t * 2.6;
        [[0, 0], [W - q, 0], [0, H - q], [W - q, H - q]].forEach(function (p, i) {
          var b = s('rect', { x: p[0], y: p[1], width: q, height: q, fill: i % 2 ? c1 : c2 }, svg);
          s('animate', { attributeName: 'fill', values: (i % 2 ? c1 : c2) + ';' + (i % 2 ? c2 : c1), dur: '1.2s', calcMode: 'discrete', repeatCount: 'indefinite' }, b);
        });
      } else {
        s('rect', Object.assign({}, base, { stroke: '#ffffff' }), svg);
        var cm = s('rect', Object.assign({}, base, {
          stroke: c1, 'stroke-linecap': 'round', 'stroke-dasharray': (P * 0.16) + ' ' + (P * 0.84)
        }), svg);
        s('animate', { attributeName: 'stroke-dashoffset', from: P, to: 0, dur: '9s', repeatCount: 'indefinite' }, cm);
      }
      caixa.insertBefore(svg, caixa.firstChild);
    }
    desenhar();
    var esp;
    window.addEventListener('resize', function () { clearTimeout(esp); esp = setTimeout(desenhar, 120); });
  }

  window.OV = {
    par: par, tema: tema, formato: formato, c1: c1, c2: c2,
    nome: par('nome', ''), redes: redes, icone: icone, icEl: icEl, el: el,
    preencher: preencher, encaixar: encaixar, decor: decor, contagem: contagem,
    listaRedes: listaRedes, moldura: moldura
  };
})();
