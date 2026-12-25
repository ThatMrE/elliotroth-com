/* The library's two extras: a spine opens its card, and the catalog can be
   searched. The page is whole without this file: the room is drawn in the
   markup and every book is in the folded lists under it. */
(function () {
  'use strict';
  var svg = document.querySelector('.er-lib-svg');
  var src = document.getElementById('er-lib-data');
  if (!svg || !src) return;
  var books;
  try { books = JSON.parse(src.textContent); } catch (e) { return; }

  var card = document.querySelector('.er-lib-card');
  var grid = (svg.getAttribute('data-grid') || '1 1').split(' ').map(Number);
  var spines = {};
  svg.querySelectorAll('.b').forEach(function (g) { spines[g.getAttribute('data-i')] = g; });
  var on = null;

  function el(tag, text) {
    var n = document.createElement(tag);
    n.textContent = text;
    return n;
  }

  function show(i, pin) {
    var b = books[i];
    if (!b) return;
    if (on) on.classList.remove('on');
    on = spines[i] || null;
    if (on) on.classList.add('on');
    if (!card) return;
    card.textContent = '';
    if (b[3] >= 0) {
      var pic = document.createElement('div');
      pic.className = 'er-lib-cover';
      pic.style.backgroundImage = 'url(/assets/library/covers.jpg)';
      pic.style.backgroundSize = (grid[0] * 96) + 'px ' + (grid[1] * 144) + 'px';
      pic.style.backgroundPosition = (-(b[3] % grid[0]) * 96) + 'px ' + (-Math.floor(b[3] / grid[0]) * 144) + 'px';
      card.appendChild(pic);
    }
    card.appendChild(el('b', b[0]));
    if (b[1]) card.appendChild(el('span', b[1]));
    var line = b[2] === 'read' ? 'Read'
      : b[2] === 'currently-reading' ? 'On the desk now'
        : b[2] === 'to-read' ? 'On hold' : 'Shelf: ' + b[2];
    if (b[5]) line += ' · ' + b[5];
    if (b[4]) line += ' · ' + b[4].toLocaleString() + ' pages';
    card.appendChild(el('span', line));
    if (b[6]) {
      var a = el('a', 'On Goodreads');
      a.href = 'https://www.goodreads.com/book/show/' + b[6];
      a.rel = 'noopener';
      card.appendChild(a);
    }
    card.hidden = false;
    card.dataset.pinned = pin ? '1' : '';
  }

  function spineOf(t) {
    var g = t && t.closest ? t.closest('.b') : null;
    return g ? g.getAttribute('data-i') : null;
  }

  svg.addEventListener('pointerover', function (e) {
    var i = spineOf(e.target);
    if (i !== null && e.pointerType === 'mouse' && !(card && card.dataset.pinned)) show(i, false);
  });
  svg.addEventListener('click', function (e) {
    var i = spineOf(e.target);
    if (i !== null) { show(i, true); return; }
    if (card) { card.hidden = true; card.dataset.pinned = ''; }
    if (on) { on.classList.remove('on'); on = null; }
  });

  /* a row in the catalog lights its spine */
  var rows = Array.prototype.slice.call(document.querySelectorAll('.er-lib-list li'));
  function light(e) {
    var li = e.target.closest ? e.target.closest('li[data-i]') : null;
    if (!li) return;
    if (on) on.classList.remove('on');
    on = spines[li.getAttribute('data-i')] || null;
    if (on) on.classList.add('on');
  }
  var drawers = document.querySelector('.er-lib-drawers');
  if (drawers) {
    drawers.addEventListener('pointerover', light);
    drawers.addEventListener('focusin', light);
  }

  /* search: filters the lists and dims every spine that does not match */
  var find = document.querySelector('.er-lib-find');
  var q = document.getElementById('er-lib-q');
  var hits = document.querySelector('.er-lib-hits');
  if (!find || !q) return;
  find.hidden = false;
  var boxes = Array.prototype.slice.call(document.querySelectorAll('.er-lib-drawer'));
  var wasOpen = boxes.map(function (d) { return d.open; });
  var hay = books.map(function (b) { return (b[0] + ' ' + b[1]).toLowerCase(); });

  q.addEventListener('input', function () {
    var term = q.value.trim().toLowerCase();
    var n = 0;
    rows.forEach(function (li) {
      var i = li.getAttribute('data-i');
      var ok = !term || hay[i].indexOf(term) !== -1;
      li.hidden = !ok;
      if (ok) n++;
      if (spines[i]) spines[i].classList.toggle('hit', !!term && ok);
    });
    svg.classList.toggle('is-finding', !!term);
    boxes.forEach(function (d, k) {
      var any = d.querySelector('li:not([hidden])');
      d.hidden = !any;
      d.open = term ? !!any : wasOpen[k];
    });
    if (hits) hits.textContent = term ? n + (n === 1 ? ' book' : ' books') : '';
  });
})();
