/* funanime — vanilla ES6 client. No frameworks, no bundler, tiny RAM footprint. */
(function () {
  'use strict';

  var STORAGE_KEY = 'funanime_watchlist';
  var FALLBACK_POSTER = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 450"%3E%3Crect width="300" height="450" fill="%231a1829"/%3E%3Ctext x="150" y="232" fill="%23ff2e93" font-size="30" font-family="sans-serif" font-weight="bold" text-anchor="middle"%3Efunanime%3C/text%3E%3C/svg%3E';

  var initial = Array.isArray(window.FUNANIME_INITIAL) ? window.FUNANIME_INITIAL : [];
  var state = {
    category: 'all',
    query: '',
    items: initial.slice(),
    watchlist: loadWatchlist(),
    hero: initial[0] || null,
    detail: null,
    activeModal: null,
    lastFocus: null
  };

  var el = {
    search: document.getElementById('searchInput'),
    searchForm: document.getElementById('searchForm'),
    clear: document.getElementById('searchClear'),
    grid: document.getElementById('grid'),
    status: document.getElementById('status'),
    sectionLabel: document.getElementById('sectionLabel'),
    listCount: document.getElementById('listCount'),
    listGrid: document.getElementById('listGrid'),
    toast: document.getElementById('toast'),
    detailModal: document.getElementById('detailModal'),
    listModal: document.getElementById('listModal'),
    aboutModal: document.getElementById('aboutModal'),
    player: document.getElementById('detailPlayer')
  };

  var toastTimer = null;
  var debounceTimer = null;

  /* ---------------------------------------------------------------- helpers */

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function setText(id, value) {
    var node = document.getElementById(id);
    if (node) node.textContent = value == null ? '' : String(value);
  }

  function findById(id, list) {
    var wanted = String(id);
    return (list || []).find(function (item) { return String(item.mal_id) === wanted; });
  }

  function poster(item) { return item && item.image_url ? item.image_url : FALLBACK_POSTER; }

  function loadWatchlist() {
    try {
      var parsed = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      return Array.isArray(parsed) ? parsed.filter(function (x) { return x && x.mal_id; }) : [];
    } catch (err) {
      return [];
    }
  }

  function persistWatchlist() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state.watchlist)); } catch (err) { /* private mode */ }
    updateListCount();
  }

  function isSaved(id) {
    return id != null && state.watchlist.some(function (x) { return String(x.mal_id) === String(id); });
  }

  function toggleSaved(item) {
    if (!item || item.mal_id == null) return;
    var existed = isSaved(item.mal_id);
    if (existed) {
      state.watchlist = state.watchlist.filter(function (x) { return String(x.mal_id) !== String(item.mal_id); });
    } else {
      state.watchlist.unshift({
        mal_id: item.mal_id,
        title: item.title || 'Untitled',
        image_url: item.image_url || '',
        score: item.score,
        type: item.type || ''
      });
    }
    persistWatchlist();
    renderWatchlist();
    updateListButtons();
    toast(existed ? 'Removed from My List' : 'Added to My List');
  }

  function toast(message) {
    el.toast.textContent = message;
    el.toast.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.toast.classList.remove('is-visible'); }, 1800);
  }

  function updateListCount() { el.listCount.textContent = String(state.watchlist.length); }

  function updateListButtons() {
    var heroBtn = document.getElementById('heroList');
    var detailBtn = document.getElementById('detailListBtn');
    if (heroBtn) {
      var heroSaved = isSaved(state.hero && state.hero.mal_id);
      heroBtn.textContent = heroSaved ? '✓ In My List' : '+ My List';
      heroBtn.setAttribute('aria-pressed', String(heroSaved));
    }
    if (detailBtn) {
      var detailSaved = isSaved(state.detail && state.detail.mal_id);
      detailBtn.textContent = detailSaved ? '✓ In My List' : '+ My List';
      detailBtn.setAttribute('aria-pressed', String(detailSaved));
    }
  }

  /* ----------------------------------------------------------------- render */

  function cardMarkup(item) {
    var score = item.score ? Number(item.score).toFixed(1) : '—';
    return '' +
      '<button class="card" type="button" data-id="' + esc(item.mal_id) + '" aria-label="Open details for ' + esc(item.title) + '">' +
        '<span class="card__poster"><img src="' + esc(poster(item)) + '" alt="Poster for ' + esc(item.title) + '" loading="lazy" decoding="async"></span>' +
        '<span class="card__score">★ ' + esc(score) + '</span>' +
        '<span class="card__type">' + esc(item.type || 'ANIME') + '</span>' +
        '<span class="card__title">' + esc(item.title) + '</span>' +
        '<span class="card__foot">' + esc(item.studio || item.year || '') + '</span>' +
      '</button>';
  }

  function renderCards(items) {
    if (!items.length) {
      el.grid.innerHTML = '<p class="empty">No titles found. Try another search or category.</p>';
      return;
    }
    el.grid.innerHTML = items.map(cardMarkup).join('');
  }

  function renderHero(item) {
    var hero = document.getElementById('hero');
    if (!hero) return;
    if (!item) { hero.hidden = true; return; }
    hero.hidden = false;
    setText('heroTitle', item.title);
    setText('heroMeta', [item.type, item.episodes ? item.episodes + ' episodes' : '', item.year].filter(Boolean).join(' · '));
    setText('heroSynopsis', item.synopsis);
    setText('heroScore', '★ ' + (item.score ? Number(item.score).toFixed(1) : '—'));
    setText('heroStatus', /airing/i.test(item.status || '') ? 'AIRING' : (item.status || 'FEATURED').toUpperCase());
    var image = document.getElementById('heroImage');
    if (image) { image.src = poster(item); image.alt = 'Poster for ' + item.title; }
    state.hero = item;
    updateListButtons();
  }

  function renderWatchlist() {
    if (!state.watchlist.length) {
      el.listGrid.innerHTML = '<p class="empty">Your list is empty. Use “+ My List” on any title.</p>';
      return;
    }
    el.listGrid.innerHTML = state.watchlist.map(function (item) {
      return '<div class="list-item">' + cardMarkup(item) +
        '<button class="list-item__remove" type="button" data-remove="' + esc(item.mal_id) + '" aria-label="Remove ' + esc(item.title) + '">Remove</button>' +
        '</div>';
    }).join('');
  }

  function syncPills() {
    document.querySelectorAll('.pill[data-category]').forEach(function (pill) {
      pill.classList.toggle('is-active', pill.dataset.category === state.category);
    });
    var labels = {
      all: 'Top Airing', top_airing: 'Top Airing', movies: 'Anime Movies',
      action: 'Action', adventure: 'Adventure', comedy: 'Comedy',
      fantasy: 'Fantasy', 'sci-fi': 'Sci-Fi', romance: 'Romance'
    };
    setText('sectionLabel', state.query ? 'results for “' + state.query + '”' : (labels[state.category] || 'Anime'));
  }

  /* ----------------------------------------------------------------- modals */

  function openModal(modal) {
    if (!modal) return;
    if (state.activeModal && state.activeModal !== modal) closeModal(true);
    state.lastFocus = document.activeElement;
    modal.hidden = false;
    state.activeModal = modal;
    document.body.classList.add('modal-open');
    var close = modal.querySelector('.modal__close');
    if (close) close.focus();
  }

  function closeModal(keepFocus) {
    if (!state.activeModal) return;
    if (state.activeModal === el.detailModal) el.player.innerHTML = ''; // release the iframe
    state.activeModal.hidden = true;
    state.activeModal = null;
    document.body.classList.remove('modal-open');
    if (!keepFocus && state.lastFocus && typeof state.lastFocus.focus === 'function') state.lastFocus.focus();
    state.lastFocus = null;
  }

  function embedUrl(url) {
    return url + (url.indexOf('?') === -1 ? '?' : '&') + 'rel=0&modestbranding=1';
  }

  function openDetail(item) {
    if (!item) return;
    state.detail = item;
    setText('detailTitle', item.title || 'Untitled');
    setText('detailAlt', [item.title_english, item.title_japanese].filter(Boolean).join(' · '));
    setText('detailType', (item.type || 'ANIME').toUpperCase());
    setText('detailMeta', [item.year, item.episodes ? item.episodes + ' episodes' : '', item.status].filter(Boolean).join(' · '));
    setText('detailSynopsis', item.synopsis || 'No synopsis available for this title.');
    setText('detailScore', item.score ? Number(item.score).toFixed(1) : '—');

    document.getElementById('detailGenres').innerHTML = (item.genres || []).map(function (genre) {
      return '<span class="chip--soft">' + esc(genre) + '</span>';
    }).join('');

    document.getElementById('detailLegal').innerHTML = (item.legal_links || []).map(function (link) {
      return '<a class="legal__link" href="' + esc(link.url) + '" target="_blank" rel="noopener noreferrer">' +
        esc(link.label) + ' <span aria-hidden="true">↗</span></a>';
    }).join('');

    el.player.innerHTML = item.trailer_embed_url
      ? '<iframe src="' + esc(embedUrl(item.trailer_embed_url)) + '" title="Official trailer for ' + esc(item.title) +
        '" allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>'
      : '<p class="player__empty">No official trailer is available. Check a legal watch link below.</p>';

    updateListButtons();
    openModal(el.detailModal);
  }

  /* ----------------------------------------------------------------- data */

  function setStatus(message) { setText('status', message); }

  async function fetchAnime() {
    var url = new URL('/api/anime', window.location.origin);
    url.searchParams.set('category', state.category);
    if (state.query) url.searchParams.set('q', state.query);

    setStatus('Loading catalog…');
    el.grid.setAttribute('aria-busy', 'true');
    try {
      var response = await fetch(url.toString(), { headers: { Accept: 'application/json' } });
      if (!response.ok) throw new Error('HTTP ' + response.status);
      var payload = await response.json();
      state.items = Array.isArray(payload.data) ? payload.data : [];
      renderCards(state.items);
      if (!state.query && state.items.length) renderHero(state.items[0]);
      var suffix = (payload.offline || (state.items[0] && state.items[0].offline))
        ? ' · offline samples'
        : (payload.cached ? ' · cached' : ' · live');
      var message = payload.error || (state.items.length + ' title' + (state.items.length === 1 ? '' : 's'));
      setStatus(payload.error ? message : message + suffix);
    } catch (err) {
      setStatus('Catalog unavailable right now. Please retry shortly.');
      if (!state.items.length) renderCards([]);
    } finally {
      el.grid.removeAttribute('aria-busy');
    }
  }

  function runSearch() {
    state.query = el.search.value.trim();
    if (state.query) state.category = 'all';
    el.clear.hidden = !el.search.value;
    syncPills();
    fetchAnime();
  }

  /* --------------------------------------------------------------- binding */

  el.search.addEventListener('input', function () {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(runSearch, 280);
  });

  el.searchForm.addEventListener('submit', function (event) {
    event.preventDefault();
    clearTimeout(debounceTimer);
    runSearch();
  });

  el.clear.addEventListener('click', function () {
    clearTimeout(debounceTimer);
    el.search.value = '';
    state.query = '';
    state.category = 'all';
    el.clear.hidden = true;
    syncPills();
    fetchAnime();
    el.search.focus();
  });

  document.querySelectorAll('.pill[data-category]').forEach(function (pill) {
    pill.addEventListener('click', function () {
      clearTimeout(debounceTimer);
      state.category = pill.dataset.category;
      state.query = '';
      el.search.value = '';
      el.clear.hidden = true;
      syncPills();
      fetchAnime();
    });
  });

  el.grid.addEventListener('click', function (event) {
    var card = event.target.closest('.card[data-id]');
    if (card) openDetail(findById(card.dataset.id, state.items));
  });

  el.listGrid.addEventListener('click', function (event) {
    var remove = event.target.closest('[data-remove]');
    if (remove) {
      toggleSaved(findById(remove.dataset.remove, state.watchlist) || { mal_id: remove.dataset.remove });
      return;
    }
    var card = event.target.closest('.card[data-id]');
    if (card) openDetail(findById(card.dataset.id, state.watchlist));
  });

  document.getElementById('listToggle').addEventListener('click', function () { openModal(el.listModal); });
  document.getElementById('aboutToggle').addEventListener('click', function () { openModal(el.aboutModal); });
  document.getElementById('footerAbout').addEventListener('click', function () { openModal(el.aboutModal); });
  document.getElementById('heroTrailer').addEventListener('click', function () { openDetail(state.hero); });
  document.getElementById('heroList').addEventListener('click', function () { toggleSaved(state.hero); });
  document.getElementById('detailListBtn').addEventListener('click', function () { toggleSaved(state.detail); });

  document.querySelectorAll('[data-close]').forEach(function (node) {
    node.addEventListener('click', function () { closeModal(); });
  });

  function trapFocus(event) {
    var panel = state.activeModal.querySelector('.modal__panel');
    var nodes = Array.from(panel.querySelectorAll('button:not([disabled]), a[href], input, iframe'))
      .filter(function (node) { return node.offsetParent !== null; });
    if (!nodes.length) return;
    var first = nodes[0];
    var last = nodes[nodes.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  }

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') {
      if (state.activeModal) closeModal();
      else if (document.activeElement === el.search) { el.search.value = ''; el.clear.hidden = true; el.search.blur(); }
      return;
    }

    var tag = (document.activeElement && document.activeElement.tagName) || '';
    var typing = ['INPUT', 'TEXTAREA', 'SELECT'].indexOf(tag) !== -1;

    if (!typing && !state.activeModal && event.key === '/') {
      event.preventDefault();
      el.search.focus();
      el.search.select();
    }
    if (!typing && !state.activeModal && event.key.toLowerCase() === 'm') {
      event.preventDefault();
      openModal(el.listModal);
    }
    if (event.key === 'Tab' && state.activeModal) trapFocus(event);
  });

  /* ------------------------------------------------------------------ init */

  syncPills();
  renderCards(state.items);
  renderHero(state.hero);
  renderWatchlist();
  updateListCount();
  updateListButtons();
  var startedOffline = window.FUNANIME_OFFLINE === true || (state.items[0] && state.items[0].offline);
  setStatus(state.items.length ? state.items.length + ' titles · ' + (startedOffline ? 'offline samples' : 'live') : 'Catalog loading…');
  el.grid.removeAttribute('aria-busy');
  if (!state.items.length) fetchAnime();
})();
