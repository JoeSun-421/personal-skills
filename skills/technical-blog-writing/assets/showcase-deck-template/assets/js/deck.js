(() => {
  const rmMQ = window.matchMedia('(prefers-reduced-motion: reduce)');
  let reduced = rmMQ.matches;
  let singlePageOverride = false;

  const metaEl = document.getElementById('deckMeta');
  let deckMeta = {
    spotlightStart: -1,
    spotlightEnd: -1,
    synthesisScene: -1,
    hashToScene: {},
    sceneToHash: [],
    cueShortNames: [],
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
  const announcer = document.getElementById('announcer');
  const scenes = Array.from(document.querySelectorAll('.deck-scene'));
  const slots = Array.from(document.querySelectorAll('.deck-slot'));
  const bgLayers = new Map(Array.from(document.querySelectorAll('.deck-bg-layer')).map((el) => [el.dataset.bg, el]));
  const bpChrome = document.getElementById('bpDeckChrome');
  const bpJumpBtns = Array.from(document.querySelectorAll('.bp-tab-btn[data-bp-jump]'));
  const rail = document.getElementById('deckRail');
  const railTrack = document.getElementById('railTrack');
  const railDots = Array.from(document.querySelectorAll('.rail-dot'));
  const railCounter = document.getElementById('railCounter');
  const railTension = document.getElementById('railTension');
  const deckCue = document.getElementById('deckCue');
  const cueLabel = document.getElementById('cueLabel');
  const cueFill = document.getElementById('cueFill');
  const cueArrow = document.getElementById('cueArrow');

  const cueShortNames = deckMeta.cueShortNames.length === scenes.length
    ? deckMeta.cueShortNames
    : scenes.map((sc, i) => sc.dataset.cueLabel || `${String(i + 1).padStart(2, '0')} Scene`);
  const sceneToHash = deckMeta.sceneToHash.length === scenes.length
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

  // 1. Single-Viewport Viscous Scroll-Resistance Deck Engine (>960px, non-reduced-motion, non-override)
  const N = scenes.length;
  let deckMode = false;
  let slotH = 900;
  let targetP = 0;
  let springP = 0;
  let lastActiveIdx = -1;
  let rafId = 0;
  let lastTs = 0;
  let pendingFocusScene = -1;
  let activeMatrixKey = 'all';
  let hashSyncReady = false;
  let hashSyncTimer = 0;
  let applyMatrixFn = null;

  // Three-phase light viscous dwell + hydraulic staggered release curve:
  // [0.00..0.24] crisp sticky hold (scene stays pinned while layered cards float gently with resistance)
  // [0.24..0.48] outgoing scene peels upward in staggered depth -> reaches 0 cleanly (zero double-exposure)
  // [0.50..0.78] incoming scene floats up from below with staggered spring levitation
  const smoothstep = (e0, e1, x) => {
    const t = Math.max(0, Math.min(1, (x - e0) / Math.max(0.0001, e1 - e0)));
    return t * t * (3 - 2 * t);
  };
  const resistCurve = (u) => smoothstep(0.22, 0.74, Math.max(0, Math.min(1, u)));

  const pauseVideosOutside = (activeIdx) => {
    scenes.forEach((sc, i) => {
      if (i === activeIdx) return;
      sc.querySelectorAll('video').forEach((v) => { if (!v.paused) v.pause(); });
    });
  };

  let settleTimer = 0;
  let settleRaf = 0;
  let lastWheelDir = 0;
  const cancelSettle = () => {
    clearTimeout(settleTimer);
    if (settleRaf) { cancelAnimationFrame(settleRaf); settleRaf = 0; }
  };
  const smoothSettleTo = (destIdx) => {
    cancelSettle();
    const startY = window.scrollY;
    const endY = Math.round(destIdx * slotH);
    if (Math.abs(endY - startY) < 2) return;
    const t0 = performance.now();
    const dur = 240;
    const tick = (now) => {
      const p = Math.min(1, (now - t0) / dur);
      const ease = 1 - Math.pow(1 - p, 3);
      window.scrollTo({ top: Math.round(startY + (endY - startY) * ease), behavior: 'instant' });
      if (p < 1) settleRaf = requestAnimationFrame(tick);
      else settleRaf = 0;
    };
    settleRaf = requestAnimationFrame(tick);
  };

  const renderDeck = (p) => {
    const clamped = Math.max(0, Math.min(N - 1, p));
    const idx = Math.min(N - 1, Math.floor(clamped));
    const frac = clamped - idx;
    const bgEased = resistCurve(frac);
    const activeIdx = frac >= 0.49 ? Math.min(N - 1, idx + 1) : idx;

    if (progressBar) progressBar.style.transform = `scaleX(${clamped / Math.max(1, N - 1)})`;
    if (topbar) topbar.classList.toggle('is-scrolled', clamped > 0.05);

    scenes.forEach((sc, i) => {
      let op = 0;
      let d1 = 40, d2 = 64, d3 = 88;
      let s1 = 0.968, s2 = 0.958, s3 = 0.948;
      let vis = false;

      if (i === idx && frac < 0.999) {
        if (frac <= 0.24) {
          const hold = smoothstep(0, 0.24, frac);
          op = 1;
          d1 = -5 * hold;
          d2 = -11 * hold;
          d3 = -16 * hold;
          s1 = 1 - 0.004 * hold;
          s2 = 1 - 0.007 * hold;
          s3 = 1 - 0.010 * hold;
          vis = true;
        } else {
          const rel = smoothstep(0.24, 0.48, frac);
          op = 1 - rel;
          d1 = -5 - 28 * rel;
          d2 = -11 - 44 * rel;
          d3 = -16 - 60 * rel;
          s1 = 0.996 - 0.030 * rel;
          s2 = 0.993 - 0.036 * rel;
          s3 = 0.990 - 0.042 * rel;
          vis = op > 0.004;
        }
      } else if (i === idx + 1 && frac > 0.49) {
        const ent = smoothstep(0.50, 0.78, frac);
        const inv = 1 - ent;
        op = ent;
        d1 = 28 * inv;
        d2 = 50 * inv;
        d3 = 74 * inv;
        s1 = 0.970 + 0.030 * ent;
        s2 = 0.958 + 0.042 * ent;
        s3 = 0.946 + 0.054 * ent;
        vis = op > 0.004;
      }

      if (i === activeIdx && Math.abs(clamped - activeIdx) < 0.004) {
        op = 1; d1 = 0; d2 = 0; d3 = 0; s1 = 1; s2 = 1; s3 = 1; vis = true;
      }

      sc.style.opacity = vis ? op.toFixed(4) : '0';
      sc.style.transform = 'none';
      sc.style.setProperty('--d1', `${d1.toFixed(1)}px`);
      sc.style.setProperty('--d2', `${d2.toFixed(1)}px`);
      sc.style.setProperty('--d3', `${d3.toFixed(1)}px`);
      sc.style.setProperty('--s1', s1.toFixed(4));
      sc.style.setProperty('--s2', s2.toFixed(4));
      sc.style.setProperty('--s3', s3.toFixed(4));
      sc.classList.toggle('is-active', i === activeIdx);
      sc.classList.toggle('is-transitioning', vis && i !== activeIdx);
      sc.setAttribute('aria-hidden', String(i !== activeIdx));
      sc.inert = i !== activeIdx;
    });

    const bgWeights = {};
    bgLayers.forEach((_, key) => { bgWeights[key] = 0; });
    const bgA = scenes[idx].dataset.bgKey;
    const bgB = scenes[Math.min(N - 1, idx + 1)].dataset.bgKey;
    if (bgA === bgB) bgWeights[bgA] = 1;
    else { bgWeights[bgA] = 1 - bgEased; bgWeights[bgB] = bgEased; }
    const bgZoom = 1 + 0.028 * Math.sin(frac * Math.PI);
    bgLayers.forEach((el, key) => {
      const w = bgWeights[key] || 0;
      el.style.opacity = w.toFixed(4);
      el.style.transform = w > 0.01 ? `scale(${bgZoom.toFixed(4)})` : 'scale(1)';
    });

    if (bpChrome && deckMeta.spotlightStart >= 0 && deckMeta.spotlightEnd >= deckMeta.spotlightStart) {
      const s0 = deckMeta.spotlightStart;
      const s1 = deckMeta.spotlightEnd;
      let chromeOp = 0;
      if (clamped >= s0 && clamped <= s1) chromeOp = 1;
      else if (clamped > s0 - 1 && clamped < s0) chromeOp = resistCurve(clamped - (s0 - 1));
      else if (clamped > s1 && clamped < s1 + 1) chromeOp = 1 - resistCurve(clamped - s1);
      const isVis = chromeOp > 0.01;
      const isInteractive = chromeOp >= 0.5;
      bpChrome.style.opacity = chromeOp.toFixed(4);
      bpChrome.style.transform = `translate3d(0, ${((1 - chromeOp) * -12).toFixed(1)}px, 0)`;
      bpChrome.style.visibility = isVis ? 'visible' : 'hidden';
      bpChrome.classList.toggle('is-interactive', isInteractive);
      bpChrome.inert = !isInteractive;
      bpJumpBtns.forEach((btn) => {
        const isOn = Number(btn.dataset.bpJump) === activeIdx;
        btn.setAttribute('aria-pressed', String(isOn));
        btn.classList.toggle('is-active', isOn);
      });
    }

    const dwellCharge = idx >= N - 1 ? 1 : Math.min(1, frac <= 0.48 ? (frac / 0.28) : (1 - (frac - 0.48) / 0.34));
    if (railTension) {
      const tension = 0.14 + Math.max(0, Math.min(1, dwellCharge)) * 0.86;
      railTension.style.transform = `scaleY(${tension.toFixed(3)})`;
    }
    if (cueFill) {
      const fillVal = activeIdx >= N - 1 ? 1 : Math.max(0.08, Math.min(1, dwellCharge));
      cueFill.style.transform = `scaleX(${fillVal.toFixed(3)})`;
    }

    if (activeIdx !== lastActiveIdx) {
      lastActiveIdx = activeIdx;
      const sc = scenes[activeIdx];
      pauseVideosOutside(activeIdx);
      if (railCounter) railCounter.textContent = String(activeIdx + 1).padStart(2, '0');
      if (deckCue && cueLabel && cueArrow) {
        if (activeIdx >= N - 1) {
          cueLabel.textContent = `Back · ${cueShortNames[0]}`;
          cueArrow.textContent = '↑';
          deckCue.setAttribute('aria-label', `Return to ${cueShortNames[0]}`);
        } else {
          cueLabel.textContent = `Hold & scroll · ${cueShortNames[activeIdx + 1]}`;
          cueArrow.textContent = '↓';
          deckCue.setAttribute('aria-label', `Advance to ${cueShortNames[activeIdx + 1]}`);
        }
      }
      const navKey = sc.dataset.nav || '';
      navLinks.forEach((a) => a.classList.toggle('is-active', a.getAttribute('href') === `#${navKey}`));
      railDots.forEach((d, i) => {
        if (i === activeIdx) d.setAttribute('aria-current', 'step');
        else d.removeAttribute('aria-current');
      });
      if (activeIdx === pendingFocusScene) {
        pendingFocusScene = -1;
        const h = sc.querySelector('h1[tabindex="-1"], h2[tabindex="-1"], h3[tabindex="-1"]');
        if (h) h.focus({ preventScroll: true });
      }
      if (hashSyncReady && window.history && window.history.replaceState) {
        clearTimeout(hashSyncTimer);
        hashSyncTimer = setTimeout(() => {
          const nextHash = (lastActiveIdx === deckMeta.synthesisScene && activeMatrixKey !== 'all')
            ? `#bp=${activeMatrixKey}`
            : sceneToHash[lastActiveIdx];
          if (nextHash && window.location.hash !== nextHash) {
            window.history.replaceState(null, '', nextHash);
          }
        }, 240);
      }
      requestAnimationFrame(updateScrollFades);
    }
  };

  // Symmetric directional magnetic detent on real wheel/trackpad gestures (effortless 22% threshold both down & up!)
  window.addEventListener('wheel', (e) => {
    if (!deckMode) return;
    const pane = e.target && e.target.closest ? e.target.closest('.pane-scroll') : null;
    if (pane && pane.scrollHeight > pane.clientHeight + 4) {
      const canUp = e.deltaY < 0 && pane.scrollTop > 1;
      const canDown = e.deltaY > 0 && (pane.scrollTop + pane.clientHeight < pane.scrollHeight - 1);
      if (canUp || canDown) return;
    }
    if (Math.abs(e.deltaY) > 1) lastWheelDir = Math.sign(e.deltaY);
    cancelSettle();
    settleTimer = setTimeout(() => {
      if (!deckMode) return;
      const pNow = Math.max(0, Math.min(N - 1, window.scrollY / Math.max(1, slotH)));
      const base = Math.floor(pNow);
      const frac = pNow - base;
      if (frac > 0.025 && frac < 0.975) {
        let dest = base;
        if (lastWheelDir > 0) dest = frac >= 0.22 ? Math.min(N - 1, base + 1) : base;
        else if (lastWheelDir < 0) dest = frac <= 0.78 ? base : Math.min(N - 1, base + 1);
        else dest = frac >= 0.48 ? Math.min(N - 1, base + 1) : base;
        smoothSettleTo(dest);
      }
    }, 150);
  }, { passive: true });

  if (deckCue) {
    deckCue.addEventListener('click', () => {
      cancelSettle();
      const nextIdx = lastActiveIdx >= N - 1 ? 0 : lastActiveIdx + 1;
      goToScene(nextIdx, false, true);
    });
  }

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

  const stepSpring = (ts) => {
    rafId = 0;
    if (!deckMode) return;
    const dt = lastTs ? Math.min(0.05, (ts - lastTs) / 1000) : 0.016;
    lastTs = ts;
    const alpha = 1 - Math.exp(-dt * 22.0);
    springP += (targetP - springP) * alpha;
    if (Math.abs(targetP - springP) < 0.0008) {
      springP = targetP;
      renderDeck(springP);
      lastTs = 0;
      return;
    }
    renderDeck(springP);
    rafId = requestAnimationFrame(stepSpring);
  };

  const kickSpring = () => {
    if (!deckMode) return;
    if (!rafId) { lastTs = 0; rafId = requestAnimationFrame(stepSpring); }
  };

  const updateTargetFromScroll = () => {
    if (!deckMode) {
      const maxS = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      if (progressBar) progressBar.style.transform = `scaleX(${Math.min(1, Math.max(0, window.scrollY / maxS))})`;
      if (topbar) topbar.classList.toggle('is-scrolled', window.scrollY > 12);
      return;
    }
    targetP = Math.max(0, Math.min(N - 1, window.scrollY / Math.max(1, slotH)));
    kickSpring();
  };

  const goToScene = (idx, instant = false, moveFocus = false, updateUrl = true) => {
    const safeIdx = Math.max(0, Math.min(N - 1, idx));
    cancelSettle();
    if (deckMode) {
      if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
      window.scrollTo({ top: Math.round(safeIdx * slotH), behavior: 'instant' });
      targetP = safeIdx;
      if (instant) { springP = safeIdx; renderDeck(springP); }
      else kickSpring();
    } else {
      scenes[safeIdx].scrollIntoView({ behavior: instant ? 'instant' : 'smooth', block: 'start' });
    }
    const sc = scenes[safeIdx];
    if (updateUrl && window.history && window.history.replaceState && sceneToHash[safeIdx]) {
      clearTimeout(hashSyncTimer);
      const nextHash = (safeIdx === deckMeta.synthesisScene && activeMatrixKey !== 'all')
        ? `#bp=${activeMatrixKey}`
        : sceneToHash[safeIdx];
      window.history.replaceState(null, '', nextHash);
    }
    if (moveFocus && sc) {
      announce(sc.dataset.label || '');
      if (!deckMode || instant || lastActiveIdx === safeIdx) {
        pendingFocusScene = -1;
        const h = sc.querySelector('h1[tabindex="-1"], h2[tabindex="-1"], h3[tabindex="-1"]');
        if (h) h.focus({ preventScroll: true });
      } else {
        pendingFocusScene = safeIdx;
      }
    }
  };

  const findVisibleSceneInFlow = () => {
    let best = 0;
    let bestDist = Infinity;
    scenes.forEach((sc, i) => {
      const d = Math.abs(sc.getBoundingClientRect().top - 64);
      if (d < bestDist) { bestDist = d; best = i; }
    });
    return best;
  };

  const syncLayoutMode = () => {
    const shouldDeck = !reduced && !singlePageOverride && window.innerWidth > 960;
    deckMode = shouldDeck;
    document.documentElement.classList.toggle('is-deck-mode', deckMode);
    document.documentElement.classList.toggle('is-single-page-override', singlePageOverride);
    if (singlePageToggle) {
      singlePageToggle.hidden = window.innerWidth <= 960 || reduced;
      singlePageToggle.textContent = singlePageOverride ? 'Interactive deck' : 'Read as single page';
    }
    if (deckMode) {
      slotH = slots[0] ? slots[0].getBoundingClientRect().height : window.innerHeight * 1.28;
      targetP = Math.max(0, Math.min(N - 1, window.scrollY / Math.max(1, slotH)));
      springP = targetP;
      renderDeck(springP);
    } else {
      cancelSettle();
      scenes.forEach((sc) => {
        sc.style.opacity = '';
        sc.style.transform = '';
        sc.style.removeProperty('--d1');
        sc.style.removeProperty('--d2');
        sc.style.removeProperty('--d3');
        sc.style.removeProperty('--s1');
        sc.style.removeProperty('--s2');
        sc.style.removeProperty('--s3');
        sc.classList.remove('is-active', 'is-transitioning');
        sc.removeAttribute('aria-hidden');
        sc.inert = false;
      });
      if (bpChrome) {
        bpChrome.inert = true;
        bpChrome.style.visibility = '';
        bpChrome.classList.remove('is-interactive');
      }
    }
    requestAnimationFrame(updateScrollFades);
  };

  if (singlePageToggle) {
    singlePageToggle.addEventListener('click', () => {
      const keep = deckMode ? Math.max(0, lastActiveIdx) : findVisibleSceneInFlow();
      singlePageOverride = !singlePageOverride;
      syncLayoutMode();
      goToScene(keep, true, false, false);
      announce(singlePageOverride
        ? `Single-page reading mode enabled; all ${N} sections visible.`
        : 'Interactive single-viewport deck mode enabled.');
    });
  }

  rmMQ.addEventListener('change', (e) => {
    reduced = e.matches;
    syncLayoutMode();
  });

  window.addEventListener('scroll', updateTargetFromScroll, { passive: true });
  window.addEventListener('resize', syncLayoutMode, { passive: true });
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

  // Keyboard PageDown / PageUp
  document.addEventListener('keydown', (e) => {
    if (!deckMode) return;
    const tag = (document.activeElement && document.activeElement.tagName || '').toUpperCase();
    if (['INPUT', 'TEXTAREA', 'SELECT', 'BUTTON', 'A'].includes(tag)) return;
    if (document.activeElement && document.activeElement.closest('svg, table, .pane-scroll')) return;
    if (e.key === 'PageDown') { e.preventDefault(); goToScene(Math.round(targetP) + 1, false, true); }
    else if (e.key === 'PageUp') { e.preventDefault(); goToScene(Math.round(targetP) - 1, false, true); }
  });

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
  railDots.forEach((dot) => {
    dot.addEventListener('click', () => goToScene(Number(dot.dataset.railIdx), false, true));
  });

  // Pointer-drag scrubbing on floating Apple Glass scroll-resistance rail
  if (rail && railTrack) {
    let dragging = false;
    const scrubRail = (clientY) => {
      if (!deckMode) return;
      const rect = railTrack.getBoundingClientRect();
      const frac = Math.max(0, Math.min(1, (clientY - rect.top) / Math.max(1, rect.height)));
      window.scrollTo({ top: Math.round(frac * (N - 1) * slotH), behavior: 'instant' });
    };
    rail.addEventListener('pointerdown', (e) => {
      if (e.target.closest('.rail-dot')) return;
      dragging = true;
      rail.classList.add('is-dragging');
      rail.setPointerCapture(e.pointerId);
      scrubRail(e.clientY);
    });
    rail.addEventListener('pointermove', (e) => { if (dragging) scrubRail(e.clientY); });
    const endDrag = () => { dragging = false; rail.classList.remove('is-dragging'); };
    rail.addEventListener('pointerup', endDrag);
    rail.addEventListener('pointercancel', endDrag);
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
      mobToggle.textContent = '+';
    };
    mobToggle.addEventListener('click', () => {
      const open = mobDrawer.classList.toggle('is-open');
      mobToggle.setAttribute('aria-expanded', String(open));
      mobToggle.textContent = open ? '×' : '+';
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
        playBtn.innerHTML = playing ? '<span aria-hidden="true">❚❚</span> Pause' : '<span aria-hidden="true">▶</span> Play';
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
