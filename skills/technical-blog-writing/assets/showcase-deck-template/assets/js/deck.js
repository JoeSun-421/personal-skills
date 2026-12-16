(() => {
  const rmMQ = window.matchMedia('(prefers-reduced-motion: reduce)');
  let reduced = rmMQ.matches;
  let singlePageOverride = false;

  const metaEl = document.getElementById('deckMeta');
  let deckMeta = {
    synthesisScene: -1,
    hashToScene: {},
    sceneToHash: [],
    matrixSceneMap: {},
    matrixLabelMap: {},
  };
  if (metaEl) {
    try { deckMeta = Object.assign(deckMeta, JSON.parse(metaEl.textContent || '{}')); } catch (_) {}
  }

  const topbar = document.getElementById('topbar');
  const progressBar = document.getElementById('scrollProgress');
  const singlePageToggle = document.getElementById('singlePageToggle');
  const navLinks = Array.from(document.querySelectorAll('#topNav a'));
  const mobToggle = document.getElementById('mobToggle');
  const mobDrawer = document.getElementById('mobDrawer');
  const topPrev = document.getElementById('topPrev');
  const topNext = document.getElementById('topNext');
  const topCounter = document.getElementById('topCounter');
  const announcer = document.getElementById('announcer');
  const scenes = Array.from(document.querySelectorAll('.deck-scene'));
  const bgLayers = new Map(Array.from(document.querySelectorAll('.deck-bg-layer')).map((el) => [el.dataset.bg, el]));
  const groupChromes = Array.from(document.querySelectorAll('.bp-deck-chrome[data-group-chrome]'));
  const bpJumpBtns = Array.from(document.querySelectorAll('.bp-tab-btn[data-bp-jump]'));

  const N = scenes.length;
  const pad2 = (n) => String(n).padStart(2, '0');
  const sceneToHash = deckMeta.sceneToHash.length === N
    ? deckMeta.sceneToHash
    : scenes.map((sc) => `#${sc.id}`);
  const hashToScene = Object.assign({}, deckMeta.hashToScene);
  scenes.forEach((sc, i) => {
    if (sc.id && hashToScene[`#${sc.id}`] === undefined) hashToScene[`#${sc.id}`] = i;
  });

  const announce = (msg) => { if (announcer) announcer.textContent = msg; };

  // 0. Async Non-Blocking Single-File Embedded Media Fallback
  let embeddedCache = null;
  const blobUrlPromises = new Map();
  const getEmbedded = () => {
    if (embeddedCache) return embeddedCache;
    const el = document.getElementById('embeddedMedia');
    if (!el) return { videos: {}, posters: {} };
    try { embeddedCache = JSON.parse(el.textContent || '{}'); } catch (_) { embeddedCache = { videos: {}, posters: {} }; }
    return embeddedCache;
  };
  const getEmbeddedVideoUrlAsync = (ep) => {
    if (blobUrlPromises.has(ep)) return blobUrlPromises.get(ep);
    const b64 = (getEmbedded().videos || {})[ep];
    if (!b64) return Promise.resolve(null);
    const p = fetch(`data:video/mp4;base64,${b64}`)
      .then((r) => r.blob())
      .then((blob) => URL.createObjectURL(blob))
      .catch(() => null);
    blobUrlPromises.set(ep, p);
    return p;
  };
  const getEmbeddedPosterUrl = (posterPath) => {
    const fname = String(posterPath || '').split('/').pop();
    const b64 = (getEmbedded().posters || {})[fname];
    return b64 ? `data:image/jpeg;base64,${b64}` : null;
  };

  let externalAssetsMissing = false;
  const applyInlinePosters = () => {
    document.querySelectorAll('video[poster]').forEach((v) => {
      const p = getEmbeddedPosterUrl(v.getAttribute('poster'));
      if (p) v.poster = p;
    });
  };
  const probeExternalAssets = () => {
    const firstVideo = document.querySelector('video[poster]');
    if (!firstVideo) return;
    const testImg = new Image();
    testImg.onerror = () => {
      externalAssetsMissing = true;
      applyInlinePosters();
    };
    testImg.src = firstVideo.getAttribute('poster');
  };
  if (document.readyState === 'loading') window.addEventListener('DOMContentLoaded', probeExternalAssets);
  else probeExternalAssets();

  // Dynamic scroll-fade affordance & conditional keyboard region semantics for bounded panes
  const updateScrollFades = () => {
    document.querySelectorAll('.pane-scroll').forEach((el) => {
      const canScroll = el.scrollHeight > el.clientHeight + 4;
      const atBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 4;
      el.classList.toggle('has-more-below', canScroll && !atBottom);
      if (canScroll) {
        el.setAttribute('tabindex', '0');
        el.setAttribute('role', 'region');
        if (el.dataset.regionLabel) el.setAttribute('aria-label', el.dataset.regionLabel);
      } else {
        el.removeAttribute('tabindex');
        el.removeAttribute('role');
        el.removeAttribute('aria-label');
      }
    });
  };
  document.querySelectorAll('.pane-scroll').forEach((el) => {
    el.addEventListener('scroll', updateScrollFades, { passive: true });
  });

  // 1. Strict Single-Slide 3D PPT Page-Turn Engine (Dynamic N slides, Zero Bottom/Right Rails)
  let deckMode = true;
  let current = 0;
  let isAnimating = false;
  let activeMatrixKey = 'all';
  let hashSyncReady = false;
  let applyMatrixFn = null;

  const pauseVideosOutside = (activeIdx) => {
    scenes.forEach((sc, i) => {
      if (i === activeIdx) return;
      sc.querySelectorAll('video').forEach((v) => { if (!v.paused) v.pause(); });
    });
  };

  const syncChrome = (idx, updateUrl = true) => {
    const sc = scenes[idx];
    if (!sc) return;
    const bgKey = sc.dataset.bgKey || 'white';
    bgLayers.forEach((el, key) => el.classList.toggle('is-active', key === bgKey));

    if (progressBar) progressBar.style.transform = `scaleX(${(idx + 1) / Math.max(1, N)})`;
    if (topbar) topbar.classList.toggle('is-scrolled', idx > 0);
    if (topCounter) topCounter.textContent = `${pad2(idx + 1)}/${pad2(N)}`;
    if (topPrev) topPrev.disabled = idx === 0;
    if (topNext) topNext.disabled = idx === N - 1;

    const navKey = sc.dataset.nav || '';
    navLinks.forEach((a) => a.classList.toggle('is-active', a.getAttribute('href') === `#${navKey}`));

    const activeGroup = sc.dataset.group || '';
    groupChromes.forEach((chrome) => {
      const show = Boolean(activeGroup) && chrome.dataset.groupChrome === activeGroup;
      chrome.classList.toggle('is-visible', show);
      chrome.inert = !show;
    });
    bpJumpBtns.forEach((btn) => {
      const isOn = Number(btn.dataset.bpJump) === idx;
      btn.setAttribute('aria-pressed', String(isOn));
      btn.classList.toggle('is-active', isOn);
    });

    if (updateUrl && hashSyncReady && window.history && window.history.replaceState) {
      const nextHash = (idx === deckMeta.synthesisScene && activeMatrixKey !== 'all')
        ? `#bp=${activeMatrixKey}`
        : sceneToHash[idx];
      if (nextHash && window.location.hash !== nextHash) {
        window.history.replaceState(null, '', nextHash);
      }
    }
    pauseVideosOutside(idx);
    requestAnimationFrame(updateScrollFades);
  };

  const goToScene = (idx, instant = false, moveFocus = false, updateUrl = true) => {
    const target = Math.max(0, Math.min(N - 1, idx));
    if (!deckMode) {
      scenes[target]?.scrollIntoView({ behavior: instant ? 'instant' : 'smooth', block: 'start' });
      current = target;
      syncChrome(target, updateUrl);
      return;
    }
    if (target === current && !instant) return;
    if (isAnimating && !instant) return;

    const prevIdx = current;
    const prevEl = scenes[prevIdx];
    const nextEl = scenes[target];
    const dir = target >= prevIdx ? 1 : -1;
    current = target;

    const finalize = () => {
      scenes.forEach((s, i) => {
        s.classList.remove('slide-out-next', 'slide-in-next', 'slide-out-prev', 'slide-in-prev');
        s.classList.toggle('is-active', i === current);
        s.setAttribute('aria-hidden', String(i !== current));
        s.inert = i !== current;
      });
      isAnimating = false;
      if (moveFocus && nextEl) {
        announce(nextEl.dataset.label || '');
        const h = nextEl.querySelector('h1[tabindex="-1"], h2[tabindex="-1"], h3[tabindex="-1"]');
        if (h) h.focus({ preventScroll: true });
      }
    };

    if (nextEl) nextEl.scrollTop = 0;
    syncChrome(current, updateUrl);

    if (instant || reduced || prevEl === nextEl) {
      finalize();
      return;
    }

    isAnimating = true;
    const outCls = dir > 0 ? 'slide-out-next' : 'slide-out-prev';
    const inCls = dir > 0 ? 'slide-in-next' : 'slide-in-prev';
    prevEl.classList.remove('is-active');
    prevEl.classList.add(outCls);
    nextEl.classList.add('is-active', inCls);
    nextEl.setAttribute('aria-hidden', 'false');
    nextEl.inert = false;
    setTimeout(finalize, nextEl.classList.contains('is-bp-scene') ? 610 : 570);
  };

  const syncLayoutMode = () => {
    const shouldDeck = !singlePageOverride;
    deckMode = shouldDeck;
    document.documentElement.classList.toggle('is-deck-mode', deckMode);
    document.documentElement.classList.toggle('is-single-page-override', singlePageOverride);
    if (singlePageToggle) {
      singlePageToggle.textContent = singlePageOverride ? 'Interactive PPT deck' : 'Read as single page';
    }
    if (deckMode) {
      scenes.forEach((sc, i) => {
        sc.classList.toggle('is-active', i === current);
        sc.setAttribute('aria-hidden', String(i !== current));
        sc.inert = i !== current;
      });
      syncChrome(current, false);
    } else {
      scenes.forEach((sc) => {
        sc.classList.remove('is-active', 'slide-out-next', 'slide-in-next', 'slide-out-prev', 'slide-in-prev');
        sc.removeAttribute('aria-hidden');
        sc.inert = false;
      });
      groupChromes.forEach((c) => { c.classList.remove('is-visible'); c.inert = true; });
    }
    requestAnimationFrame(updateScrollFades);
  };

  if (singlePageToggle) {
    singlePageToggle.addEventListener('click', () => {
      singlePageOverride = !singlePageOverride;
      syncLayoutMode();
      goToScene(current, true, false, false);
      announce(singlePageOverride
        ? `Single-page reading mode enabled; all ${N} sections visible.`
        : 'Interactive single-slide PPT mode enabled.');
    });
  }

  rmMQ.addEventListener('change', (e) => { reduced = e.matches; });
  window.addEventListener('resize', () => requestAnimationFrame(updateScrollFades), { passive: true });
  window.addEventListener('scroll', () => {
    if (deckMode) return;
    const maxS = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    if (progressBar) progressBar.style.transform = `scaleX(${Math.min(1, Math.max(0, window.scrollY / maxS))})`;
    if (topbar) topbar.classList.toggle('is-scrolled', window.scrollY > 12);
  }, { passive: true });

  syncLayoutMode();
  window.__deckGoToScene = goToScene;

  // Deep-link support on load & hashchange
  const syncFromHash = (instant = true) => {
    const h = window.location.hash;
    if (h && h.startsWith('#bp=')) {
      const hKey = h.slice(4);
      if (deckMeta.matrixSceneMap[hKey] !== undefined && typeof applyMatrixFn === 'function') {
        applyMatrixFn(hKey, false);
      }
    }
    if (h && hashToScene[h] !== undefined) {
      goToScene(hashToScene[h], instant, false, false);
    }
  };
  window.addEventListener('hashchange', () => syncFromHash(false));

  // Keyboard navigation
  document.addEventListener('keydown', (e) => {
    if (!deckMode) return;
    const tag = (document.activeElement && document.activeElement.tagName || '').toUpperCase();
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(tag)) return;
    if (document.activeElement && document.activeElement.closest('svg, table, .pane-scroll')) return;
    if (e.key === 'ArrowRight' || e.key === 'PageDown') { e.preventDefault(); goToScene(current + 1, false, true); }
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); goToScene(current - 1, false, true); }
    else if (e.key === 'Home') { e.preventDefault(); goToScene(0, false, true); }
    else if (e.key === 'End') { e.preventDefault(); goToScene(N - 1, false, true); }
  });

  // Wheel/Trackpad turn accumulator with silence re-arm (prevents double-turn from trackpad inertia)
  let wheelAcc = 0;
  let wheelArmed = true;
  let wheelSilenceTimer = 0;
  const WHEEL_THRESH = 110;
  window.addEventListener('wheel', (e) => {
    if (!deckMode) return;
    const pane = e.target && e.target.closest ? e.target.closest('.pane-scroll, .table-wrap, pre') : null;
    if (pane && pane.scrollHeight > pane.clientHeight + 4) {
      const canUp = e.deltaY < 0 && pane.scrollTop > 1;
      const canDown = e.deltaY > 0 && (pane.scrollTop + pane.clientHeight < pane.scrollHeight - 1);
      if (canUp || canDown) { wheelAcc = 0; return; }
    }
    const sc = scenes[current];
    if (sc && sc.scrollHeight > sc.clientHeight + 6) {
      const canUp = e.deltaY < 0 && sc.scrollTop > 2;
      const canDown = e.deltaY > 0 && (sc.scrollTop + sc.clientHeight < sc.scrollHeight - 2);
      if (canUp || canDown) { wheelAcc = 0; return; }
    }
    const dy = e.deltaMode === 1 ? e.deltaY * 32 : (e.deltaMode === 2 ? e.deltaY * 400 : e.deltaY);
    clearTimeout(wheelSilenceTimer);
    wheelSilenceTimer = setTimeout(() => {
      wheelArmed = true;
      wheelAcc = 0;
    }, 165);
    if (!wheelArmed) return;
    wheelAcc += dy;
    if (wheelAcc >= WHEEL_THRESH && current < N - 1) {
      wheelArmed = false; wheelAcc = 0; goToScene(current + 1, false, false);
    } else if (wheelAcc <= -WHEEL_THRESH && current > 0) {
      wheelArmed = false; wheelAcc = 0; goToScene(current - 1, false, false);
    }
  }, { passive: true });

  // Horizontal touch swipe respecting horizontally scrollable ancestors
  let touchX = 0, touchY = 0, touchBlocked = false;
  const hasHorizontalScrollAncestor = (el) => {
    let cur = el;
    while (cur && cur !== document.body) {
      if (cur.scrollWidth > cur.clientWidth + 4) {
        const ov = getComputedStyle(cur).overflowX;
        if (ov === 'auto' || ov === 'scroll') return true;
      }
      cur = cur.parentElement;
    }
    return false;
  };
  window.addEventListener('touchstart', (e) => {
    if (!deckMode || e.touches.length !== 1) return;
    touchX = e.touches[0].clientX;
    touchY = e.touches[0].clientY;
    const t = e.target;
    touchBlocked = Boolean((t && t.closest && t.closest('input, select, .table-wrap, .case-tabs')) || hasHorizontalScrollAncestor(t));
  }, { passive: true });
  window.addEventListener('touchend', (e) => {
    if (!deckMode || touchBlocked || !e.changedTouches.length) return;
    const dx = e.changedTouches[0].clientX - touchX;
    const dy = e.changedTouches[0].clientY - touchY;
    if (Math.abs(dx) > 54 && Math.abs(dx) > Math.abs(dy) * 1.35) {
      goToScene(current + (dx < 0 ? 1 : -1), false, false);
    }
  }, { passive: true });

  if (topPrev) topPrev.addEventListener('click', () => goToScene(current - 1, false, true));
  if (topNext) topNext.addEventListener('click', () => goToScene(current + 1, false, true));

  document.querySelectorAll('[data-goto-scene]').forEach((el) => {
    el.addEventListener('click', (e) => {
      if (!deckMode) return;
      e.preventDefault();
      goToScene(Number(el.dataset.gotoScene), false, true);
    });
  });
  bpJumpBtns.forEach((btn) => {
    btn.addEventListener('click', () => goToScene(Number(btn.dataset.bpJump), false, true));
  });

  // Subtle pointer specular sheen on frosted Apple Liquid Glass cards
  if (!reduced) {
    document.querySelectorAll('.glass-sheen').forEach((card) => {
      card.addEventListener('pointermove', (e) => {
        const r = card.getBoundingClientRect();
        card.style.setProperty('--gx', `${(e.clientX - r.left).toFixed(0)}px`);
        card.style.setProperty('--gy', `${(e.clientY - r.top).toFixed(0)}px`);
      }, { passive: true });
    });
  }

  // Smooth KPI Count-Up on cover load
  if (!reduced) {
    document.querySelectorAll('[data-count]').forEach((el) => {
      const target = parseFloat(el.dataset.count);
      const suffix = el.dataset.suffix || '';
      const dec = String(el.dataset.count).includes('.') ? String(el.dataset.count).split('.')[1].length : 0;
      const t0 = performance.now();
      const dur = 700;
      const step = (now) => {
        const p = Math.min(1, (now - t0) / dur);
        const ease = 1 - Math.pow(1 - p, 3);
        el.textContent = (target * ease).toFixed(dec) + suffix;
        if (p < 1) requestAnimationFrame(step);
        else el.textContent = target.toFixed(dec) + suffix;
      };
      requestAnimationFrame(step);
    });
  }

  // Mobile Menu Drawer
  if (mobToggle && mobDrawer) {
    const closeDrawer = () => {
      mobDrawer.classList.remove('is-open');
      mobToggle.setAttribute('aria-expanded', 'false');
    };
    mobToggle.addEventListener('click', () => {
      const open = mobDrawer.classList.toggle('is-open');
      mobToggle.setAttribute('aria-expanded', String(open));
    });
    mobDrawer.querySelectorAll('a').forEach((a) => a.addEventListener('click', closeDrawer));
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && mobDrawer.classList.contains('is-open')) { closeDrawer(); mobToggle.focus(); }
    });
  }

  // 2. Hero Needles Hover + Roving Tabindex Arrow Keys
  const needleProbe = document.getElementById('needleProbe');
  const bindNeedleGroup = (svgId) => {
    const svg = document.getElementById(svgId);
    if (!svg) return;
    const hits = Array.from(svg.querySelectorAll('.needle-hit'));
    const activate = (idx, focusEl = false) => {
      hits.forEach((h, i) => {
        h.classList.toggle('is-selected', i === idx);
        h.setAttribute('aria-selected', String(i === idx));
        h.setAttribute('tabindex', i === idx ? '0' : '-1');
      });
      const cur = hits[idx];
      if (needleProbe && cur && cur.dataset.probe) needleProbe.textContent = cur.dataset.probe;
      if (focusEl && cur) cur.focus();
    };
    hits.forEach((g, idx) => {
      g.addEventListener('mouseenter', () => activate(idx, false));
      g.addEventListener('click', () => activate(idx, false));
      g.addEventListener('focus', () => activate(idx, false));
      g.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); activate((idx + 1) % hits.length, true); }
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); activate((idx - 1 + hits.length) % hits.length, true); }
        else if (e.key === 'Home') { e.preventDefault(); activate(0, true); }
        else if (e.key === 'End') { e.preventDefault(); activate(hits.length - 1, true); }
        else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); activate(idx, false); }
      });
    });
  };
  bindNeedleGroup('heroNeedleSvg');
  bindNeedleGroup('heroNeedleSvgMob');

  // Mobile horizontal case-tab strip left/right fade masks
  const updateTabFades = () => {
    document.querySelectorAll('.case-tabs').forEach((el) => {
      const canScrollX = el.scrollWidth > el.clientWidth + 4;
      el.classList.toggle('has-left-fade', canScrollX && el.scrollLeft > 4);
      el.classList.toggle('at-right-end', !canScrollX || el.scrollLeft + el.clientWidth >= el.scrollWidth - 4);
    });
  };
  document.querySelectorAll('.case-tabs').forEach((el) => {
    el.addEventListener('scroll', updateTabFades, { passive: true });
  });
  window.addEventListener('resize', updateTabFades, { passive: true });

  // 3. Per-Spotlight Case Tabs
  document.querySelectorAll('.bp-card').forEach((card) => {
    const tabs = Array.from(card.querySelectorAll('.case-tab'));
    const panels = Array.from(card.querySelectorAll('.case-stage'));
    const selectTab = (tab, moveFocus = false) => {
      const key = tab.dataset.tab;
      tabs.forEach((t) => {
        const active = t === tab;
        t.classList.toggle('is-active', active);
        t.setAttribute('aria-selected', String(active));
        t.setAttribute('tabindex', active ? '0' : '-1');
      });
      panels.forEach((p) => {
        const active = p.dataset.panel === key;
        p.classList.toggle('is-active', active);
        if (!active) p.querySelectorAll('video').forEach((v) => { if (!v.paused) v.pause(); });
      });
      if (moveFocus) tab.focus();
      requestAnimationFrame(() => { updateScrollFades(); updateTabFades(); });
    };
    tabs.forEach((t, idx) => {
      t.addEventListener('click', () => selectTab(t, false));
      t.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight') { e.preventDefault(); selectTab(tabs[(idx + 1) % tabs.length], true); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); selectTab(tabs[(idx - 1 + tabs.length) % tabs.length], true); }
        else if (e.key === 'Home') { e.preventDefault(); selectTab(tabs[0], true); }
        else if (e.key === 'End') { e.preventDefault(); selectTab(tabs[tabs.length - 1], true); }
      });
    });
  });
  requestAnimationFrame(updateTabFades);

  // 4. Dual-Codec Video Players + Async Standalone Blob Fallback + Bidirectional Quote Sync
  document.querySelectorAll('.video-stage').forEach((stage) => {
    const vid = stage.querySelector('video');
    if (!vid) return;
    const playBtn = stage.querySelector('.vid-play-btn');
    const centerPlayBtn = stage.querySelector('.vid-center-play');
    const scrub = stage.querySelector('.vid-scrub');
    const ticksEl = stage.querySelector('.vid-ticks');
    const timecode = stage.querySelector('.vid-timecode');
    const statusEl = stage.querySelector('.vid-status');
    const chapBtns = Array.from(stage.querySelectorAll('.vid-chap'));
    const replayBtn = stage.querySelector('.vid-replay');
    const speedBtn = stage.querySelector('.vid-speed');
    const badgeEl = stage.querySelector('.video-badge');
    const metaEl = stage.querySelector('.video-meta');
    const panel = stage.closest('.case-stage');
    const cotCards = panel ? Array.from(panel.querySelectorAll('.cot-block[data-cot-rounds]')) : [];
    const cotSeekBtns = panel ? Array.from(panel.querySelectorAll('.cot-seek-btn')) : [];

    const baseEp = stage.dataset.ep;
    const baseDur = parseFloat(stage.dataset.duration || '0');
    const baseRounds = JSON.parse(stage.dataset.rounds || '[]');
    const baseTicks = JSON.parse(stage.dataset.ticks || '[]');
    const fpsLabel = stage.dataset.fpsLabel || '20 fps';
    let curEp = baseEp;
    let curDur = baseDur;
    let rounds = baseRounds;
    let usingFallback = false;
    let hasInteracted = false;

    const showStatus = (msg) => {
      if (!statusEl) return;
      statusEl.textContent = msg;
      statusEl.classList.toggle('is-shown', Boolean(msg));
    };

    const renderTicks = (ticks) => {
      if (!ticksEl) return;
      ticksEl.innerHTML = ticks.map((tk) => `<span class="vid-tick" style="left:${tk.pct}%" title="r${String(tk.r).padStart(2, '0')} (${tk.s.toFixed(2)}s)"></span>`).join('');
    };

    const findRoundAt = (t) => {
      for (let i = 0; i < rounds.length; i++) {
        const w = rounds[i];
        const isLast = i === rounds.length - 1;
        if (t >= w.s - 0.06 && (t < w.e || (isLast && t <= w.e + 0.08))) return w.r;
      }
      return null;
    };

    const syncUI = (t) => {
      const totalDur = curDur || vid.duration || 0;
      const clamped = Math.max(0, Math.min(totalDur, t));
      const rd = findRoundAt(clamped);
      if (scrub) {
        scrub.max = totalDur.toFixed(2);
        scrub.value = clamped.toFixed(2);
        scrub.setAttribute('aria-valuetext', `${clamped.toFixed(2)} seconds${rd !== null ? `, round ${rd}` : ''}`);
      }
      if (timecode) {
        const rdStr = rd === null ? '&mdash;' : `r${String(rd).padStart(2, '0')}`;
        timecode.innerHTML = `${clamped.toFixed(2)}s / ${totalDur.toFixed(2)}s · <strong>${rdStr}</strong>`;
      }
      chapBtns.forEach((b) => {
        const bEp = b.dataset.ep || curEp;
        const bRd = Number(b.dataset.round);
        const on = rd !== null && bEp === curEp && bRd === rd;
        b.setAttribute('aria-pressed', String(on));
        b.classList.toggle('is-primary', on);
      });
      cotCards.forEach((c) => {
        const cEp = c.dataset.cotEp || curEp;
        const cRds = (c.dataset.cotRounds || '').split(',').map(Number);
        c.classList.toggle('is-playing-round', hasInteracted && rd !== null && cEp === curEp && cRds.includes(rd));
      });
    };

    const setPlayLabel = () => {
      const playing = !vid.paused && !vid.ended;
      stage.classList.toggle('is-playing', playing);
      if (playBtn) {
        const icPlay = '<svg width="10" height="10" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><path d="M2.5 1.5l8 4.5-8 4.5z"/></svg>';
        const icPause = '<svg width="10" height="10" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><rect x="2" y="1.5" width="3" height="9" rx="0.6"/><rect x="7" y="1.5" width="3" height="9" rx="0.6"/></svg>';
        playBtn.innerHTML = playing ? `${icPause} Pause` : `${icPlay} Play`;
        playBtn.setAttribute('aria-label', playing ? 'Pause video' : 'Play video');
      }
      if (centerPlayBtn) {
        if (playing && document.activeElement === centerPlayBtn && playBtn) {
          playBtn.focus({ preventScroll: true });
        }
        centerPlayBtn.tabIndex = playing ? -1 : 0;
        centerPlayBtn.setAttribute('aria-hidden', String(playing));
      }
    };

    const activateEmbeddedFallback = async (seekTarget = null, shouldPlay = false) => {
      const blobUrl = await getEmbeddedVideoUrlAsync(curEp);
      if (!blobUrl) {
        showStatus('Video file missing next to HTML and no embedded fallback found.');
        return false;
      }
      usingFallback = true;
      showStatus('');
      vid.querySelectorAll('source').forEach((s) => s.remove());
      vid.src = blobUrl;
      vid.load();
      const onReady = () => {
        if (seekTarget !== null) {
          vid.currentTime = Math.min(seekTarget, Math.max(0, (vid.duration || curDur) - 0.04));
          syncUI(seekTarget);
        }
        if (shouldPlay) {
          vid.play().catch((err) => showStatus(`Playback blocked (${err.name}). Click Play again.`));
        }
      };
      if (vid.readyState >= 1) onReady();
      else vid.addEventListener('loadedmetadata', onReady, { once: true });
      return true;
    };

    const bindSourceFallback = () => {
      const sources = Array.from(vid.querySelectorAll('source'));
      const lastSrc = sources[sources.length - 1];
      if (lastSrc) {
        lastSrc.addEventListener('error', () => {
          if (!usingFallback) activateEmbeddedFallback(null, false);
        }, { once: true });
      }
    };
    bindSourceFallback();

    const seekAndPlay = (t, autoPlay = true) => {
      hasInteracted = true;
      showStatus('');
      if (externalAssetsMissing && !usingFallback) {
        activateEmbeddedFallback(t, autoPlay);
        return;
      }
      const doSeek = () => {
        vid.currentTime = Math.min(t, Math.max(0, (vid.duration || curDur || t + 1) - 0.04));
        syncUI(t);
      };
      if (vid.readyState >= 1) {
        doSeek();
        if (autoPlay) {
          const p = vid.play();
          if (p && p.catch) p.catch(() => { if (!usingFallback) activateEmbeddedFallback(t, true); });
        }
      } else {
        vid.addEventListener('loadedmetadata', doSeek, { once: true });
        if (autoPlay) {
          const p = vid.play();
          if (p && p.catch) {
            p.catch(() => {
              if (!usingFallback) activateEmbeddedFallback(t, true);
              else showStatus('Unable to decode video in this browser.');
            });
          }
        } else {
          vid.load();
        }
      }
    };

    const switchEpisode = (ep, newDur, newRounds, newTicks, posterUrl) => {
      curEp = ep;
      curDur = newDur;
      rounds = newRounds;
      usingFallback = false;
      if (badgeEl) badgeEl.textContent = `REC · ${ep}`;
      if (metaEl) metaEl.textContent = `${fpsLabel} · ${newDur.toFixed(2)}s`;
      renderTicks(newTicks);
      if (posterUrl) {
        vid.poster = externalAssetsMissing ? (getEmbeddedPosterUrl(posterUrl) || posterUrl) : posterUrl;
      }
      if (externalAssetsMissing) {
        activateEmbeddedFallback(null, false);
        return;
      }
      vid.removeAttribute('src');
      vid.innerHTML = `<source src="./videos/${ep}.mp4" type="video/mp4"><source src="./videos/${ep}.webm" type="video/webm">`;
      bindSourceFallback();
      vid.load();
    };

    const togglePlay = () => {
      hasInteracted = true;
      if (vid.paused) {
        if (vid.dataset.pendingSeek !== undefined) {
          const pt = parseFloat(vid.dataset.pendingSeek);
          delete vid.dataset.pendingSeek;
          vid.dataset.started = '1';
          seekAndPlay(pt, true);
          return;
        }
        const keyT = parseFloat(vid.dataset.keyTime || '0');
        if (vid.currentTime < 0.01 && keyT > 0 && !vid.dataset.started) {
          vid.dataset.started = '1';
          seekAndPlay(keyT, true);
        } else if (externalAssetsMissing && !usingFallback) {
          activateEmbeddedFallback(vid.currentTime || keyT || 0, true);
        } else {
          const p = vid.play();
          if (p && p.catch) p.catch(() => { if (!usingFallback) activateEmbeddedFallback(vid.currentTime || 0, true); });
        }
      } else {
        vid.pause();
      }
    };

    if (playBtn) playBtn.addEventListener('click', togglePlay);
    if (centerPlayBtn) centerPlayBtn.addEventListener('click', togglePlay);
    vid.addEventListener('click', togglePlay);

    if (scrub) {
      scrub.addEventListener('input', () => {
        hasInteracted = true;
        vid.dataset.started = '1';
        const t = parseFloat(scrub.value || '0');
        if (externalAssetsMissing && !usingFallback) {
          activateEmbeddedFallback(t, false);
        } else if (vid.readyState >= 1) {
          vid.currentTime = t;
          delete vid.dataset.pendingSeek;
        } else {
          vid.dataset.pendingSeek = String(t);
        }
        syncUI(t);
      });
    }

    const jumpToChapterBtn = (btn) => {
      const targetEp = btn.dataset.ep || baseEp;
      const t = parseFloat(btn.dataset.seek || '0');
      vid.dataset.started = '1';
      delete vid.dataset.pendingSeek;
      if (targetEp !== curEp) {
        const newDur = parseFloat(btn.dataset.dur || String(baseDur));
        const newRounds = btn.dataset.roundsAlt ? JSON.parse(btn.dataset.roundsAlt) : baseRounds;
        const newTicks = btn.dataset.ticksAlt ? JSON.parse(btn.dataset.ticksAlt) : baseTicks;
        switchEpisode(targetEp, newDur, newRounds, newTicks, btn.dataset.poster);
      }
      seekAndPlay(t, true);
    };

    chapBtns.forEach((btn) => btn.addEventListener('click', () => jumpToChapterBtn(btn)));

    cotSeekBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const wantEp = btn.dataset.cotSeekEp;
        const wantRd = Number(btn.dataset.cotSeekRound);
        const matchBtn = chapBtns.find((b) => (b.dataset.ep || baseEp) === wantEp && Number(b.dataset.round) === wantRd)
          || chapBtns.find((b) => (b.dataset.ep || baseEp) === wantEp);
        if (matchBtn) {
          jumpToChapterBtn(matchBtn);
        } else {
          const rw = rounds.find((w) => w.r === wantRd);
          if (rw) {
            vid.dataset.started = '1';
            delete vid.dataset.pendingSeek;
            seekAndPlay(rw.s, true);
          }
        }
      });
    });

    if (replayBtn) {
      replayBtn.addEventListener('click', () => {
        vid.dataset.started = '1';
        delete vid.dataset.pendingSeek;
        seekAndPlay(0, true);
      });
    }

    const speeds = [1, 0.5, 1.5];
    let sIdx = 0;
    if (speedBtn) {
      speedBtn.addEventListener('click', () => {
        sIdx = (sIdx + 1) % speeds.length;
        vid.playbackRate = speeds[sIdx];
        speedBtn.textContent = `${speeds[sIdx].toFixed(1)}×`;
        speedBtn.setAttribute('aria-label', `${speeds[sIdx].toFixed(1)}× playback speed`);
      });
    }

    vid.addEventListener('timeupdate', () => syncUI(vid.currentTime));
    vid.addEventListener('play', setPlayLabel);
    vid.addEventListener('pause', setPlayLabel);
    vid.addEventListener('ended', setPlayLabel);
  });

  // 5. Forest Plot <-> Matched Table Sync
  const forestRowsDesk = Array.from(document.querySelectorAll('#forestSvg .fp-row'));
  const forestRowsMob = Array.from(document.querySelectorAll('#forestSvgMob .fp-row'));
  const tableRows = Array.from(document.querySelectorAll('#matchedTable tbody tr[data-metric]'));
  const setLinked = (key) => {
    forestRowsDesk.forEach((r) => {
      const on = Boolean(key) && r.dataset.metric === key;
      r.classList.toggle('is-linked', on);
      r.setAttribute('aria-selected', String(on));
    });
    forestRowsMob.forEach((r) => {
      const on = Boolean(key) && r.dataset.metric === key;
      r.classList.toggle('is-linked', on);
      r.setAttribute('aria-selected', String(on));
    });
    tableRows.forEach((r) => r.classList.toggle('is-linked', Boolean(key) && r.dataset.metric === key));
  };
  const bindRoving = (list) => {
    list.forEach((el, idx) => {
      const k = el.dataset.metric;
      el.addEventListener('mouseenter', () => setLinked(k));
      el.addEventListener('mouseleave', () => setLinked(null));
      el.addEventListener('click', () => {
        list.forEach((o, i) => o.setAttribute('tabindex', i === idx ? '0' : '-1'));
        setLinked(k);
      });
      el.addEventListener('focus', () => {
        list.forEach((o, i) => o.setAttribute('tabindex', i === idx ? '0' : '-1'));
        setLinked(k);
      });
      el.addEventListener('blur', () => setLinked(null));
      el.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown' || e.key === 'ArrowRight') {
          e.preventDefault();
          const nxt = (idx + 1) % list.length;
          list.forEach((o, i) => o.setAttribute('tabindex', i === nxt ? '0' : '-1'));
          list[nxt].focus();
        } else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') {
          e.preventDefault();
          const prv = (idx - 1 + list.length) % list.length;
          list.forEach((o, i) => o.setAttribute('tabindex', i === prv ? '0' : '-1'));
          list[prv].focus();
        } else if (e.key === 'Home') {
          e.preventDefault();
          list.forEach((o, i) => o.setAttribute('tabindex', i === 0 ? '0' : '-1'));
          list[0].focus();
        } else if (e.key === 'End') {
          e.preventDefault();
          list.forEach((o, i) => o.setAttribute('tabindex', i === list.length - 1 ? '0' : '-1'));
          list[list.length - 1].focus();
        } else if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          setLinked(k);
        }
      });
    });
  };
  bindRoving(forestRowsDesk);
  bindRoving(forestRowsMob);
  bindRoving(tableRows);

  // 6. Synthesis Matrix Interactive Mapping <-> Spotlight Jump + Hash Sync
  const mxPills = Array.from(document.querySelectorAll('.mx-pill'));
  const mxRows = Array.from(document.querySelectorAll('#mxTable tbody tr[data-mx-row]'));
  const targetCards = Array.from(document.querySelectorAll('#targetCards .target-card'));
  const mxFilterChip = document.getElementById('mxFilterChip');
  const mxChipText = document.getElementById('mxChipText');
  const mxChipJump = document.getElementById('mxChipJump');
  const mxChipReset = document.getElementById('mxChipReset');

  const applyMatrix = (key, updateHash = true) => {
    activeMatrixKey = key;
    mxPills.forEach((p) => p.setAttribute('aria-pressed', String(p.dataset.mx === key)));
    mxRows.forEach((r) => {
      const sel = r.dataset.mxRow === key;
      r.classList.toggle('is-selected', sel);
      const btn = r.querySelector('.mx-row-btn');
      if (btn) btn.setAttribute('aria-pressed', String(sel));
    });
    if (mxFilterChip) mxFilterChip.classList.toggle('is-active', key !== 'all');
    if (mxChipText && key !== 'all') mxChipText.textContent = `${deckMeta.matrixLabelMap[key] || key.toUpperCase()} focused`;

    if (key === 'all') {
      targetCards.forEach((c) => c.classList.remove('is-primary', 'is-secondary', 'is-dim'));
      announce('Reset filter; showing all items and core targets.');
    } else {
      const row = mxRows.find((r) => r.dataset.mxRow === key);
      const prims = (row ? row.dataset.primary : '').split(' ').filter(Boolean);
      const secs  = (row ? row.dataset.secondary : '').split(' ').filter(Boolean);
      targetCards.forEach((c) => {
        const p = c.dataset.prob;
        c.classList.toggle('is-primary', prims.includes(p));
        c.classList.toggle('is-secondary', secs.includes(p));
        c.classList.toggle('is-dim', !prims.includes(p) && !secs.includes(p));
      });
      if (row) announce(`${row.dataset.announce || key} (${deckMeta.matrixLabelMap[key] || key} stage linked)`);
    }

    if (updateHash && window.history && window.history.replaceState) {
      const synthHash = sceneToHash[deckMeta.synthesisScene] || '#synthesis';
      window.history.replaceState(null, '', key === 'all' ? synthHash : `#bp=${key}`);
    }
  };

  mxPills.forEach((p) => p.addEventListener('click', () => applyMatrix(p.dataset.mx)));
  mxRows.forEach((r) => {
    const btn = r.querySelector('.mx-row-btn');
    if (btn) btn.addEventListener('click', () => applyMatrix(activeMatrixKey === r.dataset.mxRow ? 'all' : r.dataset.mxRow));
  });
  if (mxChipJump) mxChipJump.addEventListener('click', () => {
    if (deckMeta.matrixSceneMap[activeMatrixKey] !== undefined) {
      goToScene(deckMeta.matrixSceneMap[activeMatrixKey], false, true);
    }
  });
  if (mxChipReset) mxChipReset.addEventListener('click', () => applyMatrix('all'));

  applyMatrixFn = applyMatrix;
  if (window.location.hash) syncFromHash(true);
  hashSyncReady = true;
})();
