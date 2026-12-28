/* Pair a clicked title or plate with the same thing on the next page.
   The header is named in er-frame.css. Names are set only on the
   element that was used, so a title that appears twice on one page
   never collides. Without this script the page still crossfades. */
(function () {
  if (!window.CSS || !CSS.supports('view-transition-name: none')) return;
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  function ident(kind, slug) {
    return 'er-' + kind + '-' + String(slug).replace(/[^A-Za-z0-9_-]/g, '-');
  }

  function dest(url) {
    try {
      var u = new URL(url, location.href);
      if (u.origin !== location.origin) return null;
      var m = u.pathname.match(/^\/writing\/([^/]+)\/$/);
      if (m) return { kind: 'writing', slug: m[1] };
      m = u.pathname.match(/^\/research\/([^/]+)\/$/);
      if (m) return { kind: 'research', slug: m[1] };
    } catch (e) {}
    return null;
  }

  function name(el, value) {
    if (el) el.style.viewTransitionName = value;
  }

  function pairSource(info, root) {
    if (!info || !root) return;
    if (info.kind === 'writing') {
      var title = root.querySelector('.er-zine-card-t, .er-zine-t, .er-specimen-title, .er-pager-t');
      name(title || root, ident('writing', info.slug));
    }
    if (info.kind === 'research') {
      var card = root.classList && root.classList.contains('er-exp') ? root : root.closest('.er-exp');
      var plate = (card || root).querySelector('.er-plate') || document.querySelector('.er-plate--head');
      var heading = (card || root).querySelector('.er-exp-t') || document.querySelector('.er-exp-head h1');
      name(plate, ident('plate', info.slug));
      name(heading, ident('exp', info.slug));
    }
  }

  function pairDestFrom(url) {
    var info = dest(url);
    if (!info) return;
    if (info.kind === 'writing' && /^\/writing\/?$/.test(location.pathname)) {
      var link = document.querySelector('.er-zine-t[href="/writing/' + info.slug + '/"]');
      name(link, ident('writing', info.slug));
    }
    if (info.kind === 'research' && /^\/research\/?$/.test(location.pathname)) {
      var card = document.querySelector('.er-exp[href="/research/' + info.slug + '/"]');
      if (!card) return;
      name(card.querySelector('.er-plate'), ident('plate', info.slug));
      name(card.querySelector('.er-exp-t'), ident('exp', info.slug));
    }
  }

  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.target === '_blank' || a.hasAttribute('download')) return;
    pairSource(dest(a.href), a);
  }, true);

  pairDestFrom(document.referrer);
  window.addEventListener('pagereveal', function (e) {
    if (!e.viewTransition) return;
    pairDestFrom(document.referrer);
  });
})();
