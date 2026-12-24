/* er-water.js — the surface of the page.
   On a desktop with a mouse, the pointer touches water: moving it leaves a
   wake of small rings, moving it fast throws a few drops, and a click is a
   splash. It is drawn on one transparent canvas laid over the window that
   never takes a click or a scroll from the page under it.

   It is decoration and nothing else, so it stays out of the way: no touch
   screens, no narrow windows, nothing under prefers-reduced-motion, and
   the loop stops the moment the water is still. */
(function () {
  'use strict';
  if (!window.matchMedia || !window.requestAnimationFrame) return;
  var desk = matchMedia('(hover: hover) and (pointer: fine) and (min-width: 900px)');
  var calm = matchMedia('(prefers-reduced-motion: reduce)');
  var doc = document;
  var cv = null, ctx = null, W = 0, H = 0, dpr = 1;
  var rings = [], drops = [], raf = 0, last = 0;
  var px = null, py = null, pt = 0, travelled = 0;
  var TAU = Math.PI * 2;

  function size() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function ring(x, y, max, life, width, wait) {
    if (rings.length > 90) rings.shift();
    rings.push({ x: x, y: y, max: max, life: life, w: width, age: -(wait || 0) });
  }

  function drop(x, y, vx, vy, r) {
    if (drops.length > 70) return;
    drops.push({ x: x, y: y, y0: y, vx: vx, vy: vy, r: r, age: 0 });
  }

  /* a click: three rings, one after another, and a crown of drops */
  function splash(x, y) {
    ring(x, y, 70, 0.9, 2.6, 0);
    ring(x, y, 118, 1.2, 2, 0.09);
    ring(x, y, 170, 1.55, 1.4, 0.2);
    var n = 11 + Math.floor(Math.random() * 5);
    for (var i = 0; i < n; i++) {
      var a = -Math.PI / 2 + (Math.random() - 0.5) * 2.5, v = 150 + Math.random() * 260;
      drop(x + (Math.random() - 0.5) * 10, y, Math.cos(a) * v, Math.sin(a) * v, 1.6 + Math.random() * 2.6);
    }
    wake();
  }

  function move(e) {
    if (e.pointerType && e.pointerType !== 'mouse') return;
    var x = e.clientX, y = e.clientY, now = e.timeStamp || performance.now();
    if (px !== null) {
      var dx = x - px, dy = y - py, d = Math.sqrt(dx * dx + dy * dy), dt = Math.max(now - pt, 1);
      var speed = d / dt; /* px per ms */
      travelled += d;
      if (travelled > 34) {
        travelled = 0;
        ring(x, y, 20 + Math.min(speed, 3) * 16, 0.75 + Math.min(speed, 3) * 0.12, 1.5, 0);
        /* a fast hand throws water ahead of it */
        if (speed > 1.1 && Math.random() < 0.7) {
          var k = 90 + Math.random() * 90;
          drop(x, y, dx / d * k + (Math.random() - 0.5) * 60, dy / d * k * 0.4 - 120 - Math.random() * 110, 1.3 + Math.random() * 1.8);
        }
        wake();
      }
    }
    px = x; py = y; pt = now;
  }

  function down(e) {
    if (e.pointerType && e.pointerType !== 'mouse') return;
    if (e.button) return;
    splash(e.clientX, e.clientY);
  }

  function gone() { px = null; py = null; }

  function frame(now) {
    var dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    ctx.clearRect(0, 0, W, H);
    var i, r, t, a, rad;

    for (i = rings.length - 1; i >= 0; i--) {
      r = rings[i];
      r.age += dt;
      if (r.age < 0) continue;
      t = r.age / r.life;
      if (t >= 1) { rings.splice(i, 1); continue; }
      /* out fast, then slower: the way a ring really spreads */
      rad = r.max * (1 - Math.pow(1 - t, 2.2));
      a = (1 - t) * (1 - t);
      /* a dark line under a pale one, so it reads on black and on paper */
      ctx.lineWidth = r.w * (1 - t * 0.6) + 0.4;
      ctx.strokeStyle = 'rgba(6, 34, 52,' + (a * 0.34).toFixed(3) + ')';
      ctx.beginPath(); ctx.ellipse(r.x, r.y + 1.6, rad, rad * 0.86, 0, 0, TAU); ctx.stroke();
      ctx.strokeStyle = 'rgba(214, 244, 255,' + (a * 0.62).toFixed(3) + ')';
      ctx.beginPath(); ctx.ellipse(r.x, r.y, rad, rad * 0.86, 0, 0, TAU); ctx.stroke();
      if (t < 0.35) {
        ctx.fillStyle = 'rgba(214, 244, 255,' + ((0.35 - t) * 0.22).toFixed(3) + ')';
        ctx.beginPath(); ctx.ellipse(r.x, r.y, rad, rad * 0.86, 0, 0, TAU); ctx.fill();
      }
    }

    for (i = drops.length - 1; i >= 0; i--) {
      r = drops[i];
      r.age += dt;
      r.vy += 980 * dt;
      r.x += r.vx * dt; r.y += r.vy * dt;
      /* a drop that comes back down to where it left makes its own ring */
      if (r.vy > 0 && r.y >= r.y0) {
        ring(r.x, r.y0, 10 + r.r * 5, 0.55, 1.1, 0);
        drops.splice(i, 1);
        continue;
      }
      if (r.age > 2 || r.x < -20 || r.x > W + 20) { drops.splice(i, 1); continue; }
      ctx.fillStyle = 'rgba(6, 34, 52, 0.3)';
      ctx.beginPath(); ctx.arc(r.x, r.y + 1.4, r.r, 0, TAU); ctx.fill();
      ctx.fillStyle = 'rgba(214, 244, 255, 0.86)';
      ctx.beginPath(); ctx.arc(r.x, r.y, r.r, 0, TAU); ctx.fill();
      ctx.fillStyle = 'rgba(255, 255, 255, 0.95)';
      ctx.beginPath(); ctx.arc(r.x - r.r * 0.3, r.y - r.r * 0.3, r.r * 0.34, 0, TAU); ctx.fill();
    }

    raf = (rings.length || drops.length) && !doc.hidden ? requestAnimationFrame(frame) : 0;
    if (!raf) ctx.clearRect(0, 0, W, H);
  }

  function wake() {
    if (raf || doc.hidden) return;
    last = performance.now();
    raf = requestAnimationFrame(frame);
  }

  function start() {
    if (cv) return;
    cv = doc.createElement('canvas');
    cv.className = 'er-water';
    cv.setAttribute('aria-hidden', 'true');
    ctx = cv.getContext('2d');
    if (!ctx) { cv = null; return; }
    doc.body.appendChild(cv);
    size();
    window.addEventListener('resize', size);
    doc.addEventListener('pointermove', move, { passive: true });
    doc.addEventListener('pointerdown', down, { passive: true });
    doc.addEventListener('pointerleave', gone);
    window.addEventListener('blur', gone);
    doc.addEventListener('visibilitychange', wake);
  }

  function stop() {
    if (!cv) return;
    if (raf) cancelAnimationFrame(raf);
    raf = 0; rings = []; drops = []; gone();
    window.removeEventListener('resize', size);
    doc.removeEventListener('pointermove', move);
    doc.removeEventListener('pointerdown', down);
    doc.removeEventListener('pointerleave', gone);
    window.removeEventListener('blur', gone);
    doc.removeEventListener('visibilitychange', wake);
    cv.parentNode.removeChild(cv);
    cv = null; ctx = null;
  }

  function sync() { if (desk.matches && !calm.matches) start(); else stop(); }
  if (desk.addEventListener) {
    desk.addEventListener('change', sync);
    calm.addEventListener('change', sync);
  }
  if (doc.body) sync(); else doc.addEventListener('DOMContentLoaded', sync);
})();
