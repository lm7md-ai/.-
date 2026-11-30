(() => {
  'use strict';
  const motion = window.NabdMotion;
  if (!motion) return;
  const root = document.documentElement;
  const enabled = () => root.dataset.motion !== 'off';
  const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const allow = () => enabled() && !reduce();
  const cards = '#feedGrid [data-motion-card], #cards [data-motion-card]';
  const pendingCards = new Map();
  const cardGroups = new WeakMap();
  /* One shared decoded-image cache: switching قائمة ↔ بطاقات never re-flashes
     a decoded cover, and the shimmer only runs for genuinely new media. */
  const loadedMedia = new Map();
  let notice;

  const cardObserver = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    const visible = [];
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting) continue;
      const group = pendingCards.get(target);
      pendingCards.delete(target);
      cardObserver.unobserve(target);
      if (!group || !target.isConnected) continue;
      group.seen.add(target.dataset.motionCard);
      if (group.seen.size > 8) { motion.reveal([target]); continue; }
      visible.push(target);
    }
    motion.reveal(visible);
    /* A 100px bottom margin starts the entrance before the card reaches the
       fold and a 1% threshold counts it as seen as soon as any sliver shows, so
       nothing waits below the viewport while the reader is already looking. */
  }, { rootMargin: '0px 0px 100px 0px', threshold: .01 }) : null;

  motion.watchCards = (container, view) => {
    if (!container) return;
    for (const image of container.querySelectorAll('.card-image img')) rememberMedia(image);
    const previous = cardGroups.get(container);
    const group = previous?.view === view ? previous : { view, seen: new Set() };
    cardGroups.set(container, group);
    for (const [element] of pendingCards) {
      if (element.isConnected) continue;
      cardObserver?.unobserve(element);
      pendingCards.delete(element);
    }
    const fresh = [...container.children].filter(element => element.dataset.motionCard && !group.seen.has(element.dataset.motionCard));
    if (!cardObserver) {
      motion.reveal(fresh);
      fresh.forEach(element => group.seen.add(element.dataset.motionCard));
      return;
    }
    for (const element of fresh) {
      pendingCards.set(element, group);
      cardObserver.observe(element);
    }
  };

  function rememberMedia(image) {
    const src = image.getAttribute('src');
    if (!src) return;
    if (loadedMedia.get(src) === 'ok') { delete image.dataset.pending; image.dataset.loaded = 'true'; return; }
    const mark = () => { loadedMedia.set(src, 'ok'); delete image.dataset.pending; image.dataset.loaded = 'true'; };
    if (image.complete && image.naturalWidth > 0) { mark(); return; }
    image.dataset.pending = 'true';
    image.addEventListener('load', mark, { once: true });
    image.addEventListener('error', () => { loadedMedia.set(src, 'error'); image.hidden = true; }, { once: true });
  }
  motion.rememberMedia = rememberMedia;

  /* Cursor spotlight and hero coordinate grid.
     One pointermove listener feeds two consumers: a card writes --mx/--my so its
     border glow follows the pointer, and the edition hero writes --hero-x/
     --hero-y so its architectural grid drifts a few pixels. Both are written in
     a single rAF pass and read only by background-position / gradient stops, so
     neither triggers layout. Nothing runs when motion is off or on touch. */
  let spotFrame = 0, spotTarget = null, spotX = 0, spotY = 0;
  let pointerFxReady = false;
  function paintSpot() {
    spotFrame = 0;
    const host = spotTarget;
    if (!host || !host.isConnected) return;
    const rect = host.getBoundingClientRect();
    host.style.setProperty('--mx', `${Math.round(spotX - rect.left)}px`);
    host.style.setProperty('--my', `${Math.round(spotY - rect.top)}px`);
  }
  function setupPointerFx() {
    if (pointerFxReady || !allow()) return;
    pointerFxReady = true;
    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    document.addEventListener('pointermove', event => {
      const card = event.target.closest?.('.article-card, .opportunity-card');
      if (card) {
        spotTarget = card; spotX = event.clientX; spotY = event.clientY;
        if (!spotFrame) spotFrame = requestAnimationFrame(paintSpot);
      }
      const edition = event.target.closest?.('.edition');
      if (edition) {
        const rect = edition.getBoundingClientRect();
        /* a small, damped drift: the grid echoes the pointer, not chases it */
        const dx = ((event.clientX - rect.left) / Math.max(1, rect.width) - .5) * 14;
        const dy = ((event.clientY - rect.top) / Math.max(1, rect.height) - .5) * 10;
        edition.style.setProperty('--hero-x', dx.toFixed(1));
        edition.style.setProperty('--hero-y', dy.toFixed(1));
      }
    }, { passive: true });
  }
  motion.setupPointerFx = setupPointerFx;

  /* Scroll state for the glass masthead: one passive scroll listener toggles a
     single root attribute past a small threshold, and CSS does the rest. */
  function setupScrollState() {
    if (scrollStateReady) return;
    scrollStateReady = true;
    let ticking = false;
    const apply = () => {
      ticking = false;
      const scrolled = window.scrollY > 12;
      if (String(scrolled) !== root.dataset.scrolled) root.dataset.scrolled = String(scrolled);
    };
    window.addEventListener('scroll', () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(apply);
    }, { passive: true });
    apply();
  }
  let scrollStateReady = false;
  motion.setupScrollState = setupScrollState;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setupScrollState, { once: true });
  else setupScrollState();
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setupPointerFx, { once: true });
  else setupPointerFx();

  motion.captureCards = container => {
    if (!allow() || !container) return null;
    return new Map([...container.children].filter(element => element.dataset.motionCard).slice(0, 40)
      .map(element => [element.dataset.motionCard, element.getBoundingClientRect()]));
  };

  /* Real FLIP: measure, let the caller re-render, then glide the same nodes
     into their new formation with transform only. */
  motion.moveCards = (container, previous) => {
    if (!previous?.size || !allow()) return;
    const moved = [];
    for (const element of container.children) {
      const before = previous.get(element.dataset.motionCard);
      if (!before) continue;
      const after = element.getBoundingClientRect();
      if (after.bottom < 0 || after.top > innerHeight + 260) continue;
      const x = Math.max(-145, Math.min(before.left - after.left, 145));
      const y = Math.max(-70, Math.min(before.top - after.top, 70));
      if (Math.abs(x) + Math.abs(y) > 3) moved.push([element, x, y]);
    }
    for (const [element, x, y] of moved.slice(0, 12)) {
      motion.animate(element, [
        { transform: `translate(${x}px, ${y}px)` },
        { transform: 'translate(0px, 0px)' }
      ], { duration: 380, easing: 'cubic-bezier(0.22,1,0.36,1)' });
    }
  };

  /* Reader outline: smooth section scroll plus an animated indicator. */
  motion.outlineReader = content => {
    const panel = content?.closest('.detail-panel, dialog');
    const header = panel?.querySelector('.detail-top, .dialog-head');
    if (!header) return;
    header.querySelector('.reader-outline')?.remove();
    const sections = [...content.querySelectorAll('[data-reader-title]')];
    if (sections.length < 2) return;
    const nav = document.createElement('nav');
    nav.className = 'reader-outline';
    nav.setAttribute('aria-label', 'أقسام التفاصيل');
    const marker = document.createElement('span');
    marker.className = 'nav-motion-marker';
    marker.setAttribute('aria-hidden', 'true');
    marker.hidden = true;
    const entries = sections.map((section, index) => {
      if (!section.id) section.id = 'reader-section-' + index;
      section.tabIndex = -1;
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = section.dataset.readerTitle;
      button.setAttribute('aria-controls', section.id);
      button.addEventListener('click', () => {
        const top = section.getBoundingClientRect().top - panel.getBoundingClientRect().top + panel.scrollTop - header.offsetHeight - 10;
        panel.scrollTo({ top: Math.max(0, top), behavior: allow() ? 'smooth' : 'auto' });
        section.focus({ preventScroll: true });
      });
      nav.append(button);
      return { section, button };
    });
    entries[0].button.setAttribute('aria-current', 'location');
    nav.append(marker);
    header.append(nav);
    const place = () => {
      const active = nav.querySelector('[aria-current="location"]');
      if (!active || !nav.offsetWidth) { marker.hidden = true; return; }
      const box = nav.getBoundingClientRect(), item = active.getBoundingClientRect();
      marker.hidden = false;
      paintMarker(marker, markerGeometry(nav, item, box, nav.scrollLeft));
    };
    panel.dataset.readerOutline = 'ready';
    place();
    if (allow()) requestAnimationFrame(place);
  };

  motion.counter = (element, value) => {
    if (!element) return;
    if (element.textContent === value) return;
    element.textContent = value;
    if (!allow()) return;
    motion.animate(element, [
      { opacity: .3, transform: 'translateY(8px) scale(.86)' },
      { opacity: 1, transform: 'translateY(-2px) scale(1.14)', offset: .68 },
      { opacity: 1, transform: 'translateY(0) scale(1)' }
    ], { duration: 360, easing: 'cubic-bezier(0.34,1.56,0.64,1)' });
  };

  /* Every modal panel enters with one shared, GPU-only transition. It is a CSS
     animation (not a Web Animations one) so a headless audit can read the
     animation-name off computed style. */
  motion.openPanel = element => {
    if (!element) return;
    element.dataset.entering = '';
    setTimeout(() => { if (element.isConnected) delete element.dataset.entering; }, 320);
  };

  /* A one-shot burst rendered inside the pressed control: the tactile "yes"
     for saving, following or registering. */
  motion.burst = element => {
    if (!element?.isConnected) return;
    element.querySelector('.motion-burst')?.remove();
    const burst = document.createElement('span');
    burst.className = 'motion-burst';
    burst.setAttribute('aria-hidden', 'true');
    element.append(burst);
    setTimeout(() => burst.remove(), 720);
    return burst;
  };

  /* Month changes slide the grid in from the direction of travel. */
  motion.slideMonth = (element, direction = -1) => {
    if (!element) return;
    element.dataset.monthDirection = direction < 0 ? 'prev' : 'next';
    motion.animate(element, [
      { opacity: 0, transform: `translateX(${direction < 0 ? -16 : 16}px)` },
      { opacity: 1, transform: 'translateX(0px)' }
    ], { duration: 320, easing: 'cubic-bezier(0.22,1,0.36,1)' });
  };

  motion.confirm = element => {
    if (!element?.isConnected || !allow()) return;
    motion.animate(element, [{ transform: 'scale(.96)' }, { transform: 'scale(1.1)', offset: .46 }, { transform: 'scale(1)' }],
      { duration: 380, easing: 'cubic-bezier(0.34,1.56,0.64,1)' });
    /* The pop is the tactile half of the confirmation; the ring is the visible
       one. Both fire from the control that was pressed. */
    motion.ringBurst?.(element.closest('button') || element);
  };

  function setupAmbient() {
    const progress = document.createElement('div');
    progress.className = 'motion-progress';
    progress.setAttribute('aria-hidden', 'true');
    document.body.append(progress);
    const scenes = [...document.querySelectorAll('.experience-scene')];
    let frame = 0;
    const schedule = () => {
      if (frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        if (!allow()) return;
        const distance = root.scrollHeight - innerHeight;
        const fraction = distance > 0 ? Math.max(0, Math.min(1, scrollY / distance)) : 0;
        progress.style.transform = `scaleX(${fraction})`;
        for (const scene of scenes) {
          if (scene.closest('[hidden]')) continue;
          const rect = scene.getBoundingClientRect();
          const offset = Math.max(0, Math.min(16, (innerHeight * .35 - rect.top) * .04));
          scene.style.setProperty('--scene-y', `${offset.toFixed(1)}px`);
        }
      });
    };
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    schedule();
    document.addEventListener('visibilitychange', () => root.toggleAttribute('data-page-hidden', document.hidden));
    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(entries => {
        for (const entry of entries) entry.target.toggleAttribute('data-signal-visible', entry.isIntersecting);
      }, { threshold: .07 });
      document.querySelectorAll('#edition, .intro').forEach(section => observer.observe(section));
    }
  }

  /* Reading progress inside the Reader + synced outline of the three sections. */
  function setupPanelProgress() {
    for (const panel of document.querySelectorAll('.detail-panel, dialog#dialog')) {
      if (panel.querySelector(':scope > .panel-progress')) continue;
      const meter = document.createElement('div');
      meter.className = 'panel-progress';
      meter.setAttribute('aria-hidden', 'true');
      panel.prepend(meter);
      let frame = 0;
      panel.addEventListener('scroll', () => {
        if (frame) return;
        frame = requestAnimationFrame(() => {
          frame = 0;
          const distance = panel.scrollHeight - panel.clientHeight;
          const fraction = distance > 0 ? Math.max(0, Math.min(1, panel.scrollTop / distance)) : 0;
          meter.style.transform = `scaleX(${fraction})`;
          const nav = panel.querySelector('.reader-outline');
          if (!nav) return;
          const buttons = [...nav.querySelectorAll('button[aria-controls]')];
          const bottom = panel.querySelector('.detail-top, .dialog-head')?.getBoundingClientRect().bottom + 24 || 0;
          let active = buttons[0];
          for (const button of buttons) {
            const section = document.getElementById(button.getAttribute('aria-controls'));
            if (section && section.getBoundingClientRect().top <= bottom) active = button;
          }
          if (fraction >= .995) active = buttons.at(-1);
          for (const button of buttons) {
            if (button === active) button.setAttribute('aria-current', 'location');
            else button.removeAttribute('aria-current');
          }
        });
      }, { passive: true });
    }
  }

  /* Sliding pill under every tab list, RTL aware because it measures boxes. */
  function setupDialogs() {
    for (const dialog of document.querySelectorAll('dialog')) {
      if (dialog.dataset.motionDialog) continue;
      dialog.dataset.motionDialog = '';
      new MutationObserver(() => {
        if (dialog.open && !dialog.dataset.opened) {
          dialog.dataset.opened = '';
          dialog.dispatchEvent(new CustomEvent('nabdh:dialog-open'));
        } else if (!dialog.open && dialog.dataset.opened) {
          delete dialog.dataset.opened;
        }
      }).observe(dialog, { attributes: true, attributeFilter: ['open'] });
    }
  }

  const navMarkers = new WeakMap();

  /* How a track wants its indicator drawn.
     - `pill`  : the tabs are rounded chips, so the bar is inset inside the chip.
     - `bar`   : flat tabs, so the bar is an underline just above the bottom edge.
     A rounded chip with the bar at its outer bottom edge is exactly what read
     as a stray floating line in Ctrl K and the Reader outline. */
  function markerGeometry(track, item, parent, scrollLeft) {
    const style = getComputedStyle(track);
    /* Two idiomatic indicators, each native to the shape of its track:
       `pill` tracks get a filled rounded highlight that slides *behind* the
       active chip; flat tab rows get a thin bar under the active tab.
       A 3px bar inside a 44px pill could never stay off the rounded corners —
       that corner overshoot is what read as a stray line. */
    const pill = parseFloat(style.getPropertyValue('--marker-inset')) > 0;
    const x = item.left - parent.left + scrollLeft;
    if (pill) {
      return { mode: 'pill', width: item.width, height: item.height, x, y: item.top - parent.top, radius: item.height / 2 };
    }
    const width = Math.max(10, item.width * .55);
    return {
      mode: 'bar', width,
      x: x + (item.width - width) / 2,
      y: item.bottom - parent.top - 4, radius: 3
    };
  }

  function paintMarker(marker, geo) {
    marker.dataset.markerMode = geo.mode;
    marker.style.setProperty('--nav-width', `${geo.width}px`);
    marker.style.setProperty('--nav-height', `${geo.height || 3}px`);
    marker.style.setProperty('--nav-x', `${geo.x}px`);
    marker.style.setProperty('--nav-y', `${geo.y}px`);
    marker.style.setProperty('--nav-radius', `${geo.radius}px`);
  }

  function setupNavMotion(scope) {
    for (const nav of (scope || document).querySelectorAll('.primary-nav, .topics, .views, .search-scopes, .reader-outline, .seg')) {
      if (navMarkers.has(nav)) { navMarkers.get(nav)(); continue; }
      let marker = nav.querySelector(':scope > .nav-motion-marker');
      /* Only one indicator per tab list: the outline inside the Reader is
         created with its own marker, so never duplicate it. */
      if (!marker) {
        marker = document.createElement('span');
        marker.className = 'nav-motion-marker';
        marker.setAttribute('aria-hidden', 'true');
        nav.append(marker);
      }
      nav.setAttribute('data-motion-nav', '');
      let frame = 0;
      const update = () => {
        if (frame) return;
        frame = requestAnimationFrame(() => {
          frame = 0;
          if (nav.closest('[hidden]')) { marker.hidden = true; return; }
          const active = nav.querySelector('[aria-current="page"], [aria-current="location"], [aria-pressed="true"]');
          if (!active || !nav.offsetWidth) { marker.hidden = true; return; }
          const parent = nav.getBoundingClientRect(), item = active.getBoundingClientRect();
          if (item.width < 2 || item.height < 2) { marker.hidden = true; return; }
          /* Never park the indicator over content that is clipped away: it only
             shows when the active item is really inside the visible track. */
          if (item.left < parent.left - 1 || item.left + item.width > parent.right + 1) { marker.hidden = true; return; }
          marker.hidden = false;
          const geo = markerGeometry(nav, item, parent, nav.scrollLeft);
          paintMarker(marker, geo);
          /* A track that was measured while its surface was still 0-width
             (a dialog that had not entered the top layer yet) is corrected on
             the first frame where it really has a box, instead of parking a few
             pixels off its chip for the rest of the session. */
          if (!nav.dataset.markerSettled && nav.offsetWidth > 0) {
            nav.dataset.markerSettled = '';
            requestAnimationFrame(() => { navMarkers.get(nav)?.(); });
          }
        });
      };
      navMarkers.set(nav, update);
      new MutationObserver(update).observe(nav, { subtree: true, attributes: true, attributeFilter: ['aria-current', 'aria-pressed'] });
      if ('ResizeObserver' in window) new ResizeObserver(update).observe(nav);
      nav.addEventListener('scroll', update, { passive: true });
      update();
    }
  }
  motion.refreshNav = setupNavMotion;

  function setupPointerGlow() {
    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    const surfaces = `${cards}, .edition-lead-wrap, .edition-opportunity, .edition-digest, .prep-grid .box, .charts .box, .search-result`;
    let active, sample, frame = 0;
    document.addEventListener('pointermove', event => {
      if (event.pointerType !== 'mouse' || !allow()) return;
      const surface = event.target.closest(surfaces);
      if (surface !== active) active = surface;
      if (!active) return;
      sample = [event.clientX, event.clientY];
      if (frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        if (!active?.isConnected || !allow()) return;
        const rect = active.getBoundingClientRect();
        active.style.setProperty('--spot-x', `${sample[0] - rect.left}px`);
        active.style.setProperty('--spot-y', `${sample[1] - rect.top}px`);
      });
    }, { passive: true });
  }

  /* ---------- Section-change motion ---------------------------------------- */
  /* A section switch is one gesture and should read as one: the masthead ribbon
     sweeps, the Sadu band re-lights, and the grid slides in from the reading
     direction. Everything here is transform/opacity only, and the whole block
     is skipped when motion is off or reduced. */
  let ribbon, ribbonTimer, ribbonFrame;

  function playSectionRibbon() {
    if (!allow() || !ribbon) return;
    cancelAnimationFrame(ribbonFrame);
    ribbon.classList.remove('is-sweeping');
    /* Force the animation to restart on a repeated switch: reading offsetWidth
       would force a synchronous layout, and a rAF boundary is free. */
    ribbonFrame = requestAnimationFrame(() => {
      ribbonFrame = requestAnimationFrame(() => ribbon.classList.add('is-sweeping'));
    });
    clearTimeout(ribbonTimer);
    ribbonTimer = setTimeout(() => ribbon.classList.remove('is-sweeping'), 820);
  }

  /* The Sadu band carries a gold-emerald sheen on every section change. The
     stylesheet owns the keyframes; this only re-arms the animation. */
  function relightSadu() {
    const band = document.querySelector('.sadu-band');
    if (!band || !allow()) return;
    band.classList.remove('is-relit');
    requestAnimationFrame(() => requestAnimationFrame(() => band.classList.add('is-relit')));
  }

  function slideGrid(direction) {
    const grid = document.getElementById('feedGrid');
    if (!grid || !allow()) return;
    grid.classList.remove('is-switching');
    grid.dataset.switchDir = direction;
    requestAnimationFrame(() => {
      grid.classList.add('is-switching');
      setTimeout(() => grid.classList.remove('is-switching'), 260);
    });
  }

  /* Called by the app on every setView. Direction is derived from the order of
     the sections in the nav, so moving right in the rail always slides the same
     way and the movement carries meaning rather than decoration. */
  motion.sectionSwitch = function sectionSwitch(from, to) {
    const rail = [...document.querySelectorAll('.primary-nav [data-nav]')];
    const order = rail.map(b => b.dataset.nav);
    const a = order.indexOf(from), b = order.indexOf(to);
    /* In RTL the next section sits to the left, so it enters from the left. */
    const direction = a === -1 || b === -1 || a === b ? 'forward' : (b > a ? 'forward' : 'back');
    playSectionRibbon();
    relightSadu();
    slideGrid(direction);
  };

  function setupRibbon() {
    if (ribbon) return;
    const mast = document.querySelector('.masthead');
    if (!mast) return;
    ribbon = mast.querySelector('.nav-progress-ribbon');
    if (!ribbon) {
      ribbon = document.createElement('span');
      ribbon.className = 'nav-progress-ribbon';
      ribbon.setAttribute('aria-hidden', 'true');
      mast.append(ribbon);
    }
  }

  /* ---------- Click and press feedback ------------------------------------- */
  /* A ripple is one injected span per activation, removed on animationend. It
     expands from the exact pointer coordinates through --rx/--ry so the shape
     grows out of the finger rather than the middle of the button. */
  function setupPressFeedback() {
    if (!document.documentElement.dataset.pressReady) document.documentElement.dataset.pressReady = '';
    document.addEventListener('pointerdown', event => {
      const target = event.target.closest?.(
        'button, [role="tab"], .chip, .nav-link, .tag, .views button, .topics button, [data-save], [data-copy], [data-open]');
      if (!target || !allow()) return;
      if (target.disabled || target.getAttribute('aria-disabled') === 'true') return;
      const rect = target.getBoundingClientRect();
      if (rect.width < 8 || rect.height < 8) return;
      const ink = document.createElement('span');
      ink.className = 'nabd-ripple';
      ink.setAttribute('aria-hidden', 'true');
      ink.style.setProperty('--rx', `${Math.round(event.clientX - rect.left)}px`);
      ink.style.setProperty('--ry', `${Math.round(event.clientY - rect.top)}px`);
      ink.addEventListener('animationend', () => ink.remove(), { once: true });
      /* A press that never animates (reduced motion mid-session, a detached
         node) must not leave the span behind. */
      setTimeout(() => ink.remove(), 600);
      if (getComputedStyle(target).position === 'static') target.style.position = 'relative';
      target.append(ink);
    }, { passive: true });
  }

  /* ---------- Bookmark / copy ring burst ----------------------------------- */
  /* A ring expands around the icon of the control that was just activated, so
     the confirmation is attached to the thing that was pressed. */
  motion.ringBurst = function ringBurst(control) {
    if (!control || !allow()) return;
    const host = control.querySelector('.nabd-icon') || control;
    const ring = document.createElement('span');
    ring.className = 'nabd-ring';
    ring.setAttribute('aria-hidden', 'true');
    ring.addEventListener('animationend', () => ring.remove(), { once: true });
    setTimeout(() => ring.remove(), 700);
    if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
    host.append(ring);
  };

  /* ---------- Click sparks ------------------------------------------------- */
  /* 6-8 tiny geometric rays bursting from the exact pointer position over
     360ms. Each one is a composited span (transform + opacity only); the whole
     cluster is a single host node removed on the last animationend. */
  motion.sparks = function sparks(control, point) {
    if (!control || !allow()) return;
    const rect = control.getBoundingClientRect();
    if (rect.width < 8 || rect.height < 8) return;
    const x = point && (point.x || point.y) ? point.x : rect.left + rect.width / 2;
    const y = point && (point.x || point.y) ? point.y : rect.top + rect.height / 2;
    const count = 7;
    const host = document.createElement('span');
    host.className = 'nabd-sparks';
    host.setAttribute('aria-hidden', 'true');
    host.style.setProperty('--sx', `${Math.round(x)}px`);
    host.style.setProperty('--sy', `${Math.round(y)}px`);
    let live = count;
    const retire = () => { if (--live <= 0) host.remove(); };
    for (let i = 0; i < count; i++) {
      const ray = document.createElement('i');
      /* Even fan with a slight jitter so the burst reads as a spark, not a
         mechanical cog. Gold and emerald alternate, diamonds every third. */
      const angle = (360 / count) * i + (i % 2 ? 9 : -7);
      ray.style.setProperty('--a', `${angle}deg`);
      ray.style.setProperty('--d', `${18 + (i % 3) * 5}px`);
      ray.dataset.shape = i % 3 === 0 ? 'diamond' : 'ray';
      ray.dataset.tone = i % 2 === 0 ? 'gold' : 'emerald';
      ray.addEventListener('animationend', retire, { once: true });
      host.append(ray);
    }
    setTimeout(() => host.remove(), 700);
    document.body.append(host);
  };

  /* ---------- Desktop micro-tilt + magnetic CTAs --------------------------- */
  /* Both effects are pure decoration: they run only for a fine pointer with
     hover, they are one rAF per frame, and they reset on leave so a card can
     never be left stranded at an angle. */
  /* Tests and embedded contexts sometimes report a coarse pointer even though a
     mouse is driving the page. Exposing the two setups lets the caller re-arm
     them after correcting the capability probe; it is inert in normal use. */
  motion.__forcePointer = () => {
    pointerFxReady = false;
    setupPointerFx();
    setupMicroTilt();
    setupMagnetic();
  };

  function setupMicroTilt() {
    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    const tiltable = '.article-card, .opportunity-card, .edition-digest, .library-card';
    let host = null, frame = 0, sample = null;

    const paint = () => {
      frame = 0;
      if (!host || !host.isConnected) return;
      if (!allow()) { reset(); return; }
      const rect = host.getBoundingClientRect();
      const px = (sample[0] - rect.left) / Math.max(1, rect.width);
      const py = (sample[1] - rect.top) / Math.max(1, rect.height);
      /* ±2.5deg is the whole budget: enough to feel alive, never enough to
         break a line of text out of alignment with its neighbour. */
      const ry = (px - .5) * 5;
      const rx = (py - .5) * -5;
      host.style.setProperty('--tilt-x', `${rx.toFixed(2)}deg`);
      host.style.setProperty('--tilt-y', `${ry.toFixed(2)}deg`);
      host.classList.add('is-tilting');
    };

    const reset = () => {
      if (!host) return;
      host.classList.remove('is-tilting');
      host.style.removeProperty('--tilt-x');
      host.style.removeProperty('--tilt-y');
    };

    document.addEventListener('pointermove', event => {
      if (event.pointerType !== 'mouse' || !allow()) return;
      const next = event.target.closest?.(tiltable) || null;
      if (next !== host) { reset(); host = next; }
      if (!host) return;
      sample = [event.clientX, event.clientY];
      if (!frame) frame = requestAnimationFrame(paint);
    }, { passive: true });

    document.addEventListener('pointerleave', reset, { passive: true });
    document.addEventListener('pointerout', event => {
      if (!event.relatedTarget && host) reset();
    }, { passive: true });
  }

  function setupMagnetic() {
    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    const magnets = '#theme, #global-search, .edition-lead-wrap a[href], .cta, [data-magnetic], .detail-links a[href]:first-child';
    let host = null, frame = 0, sample = null;

    const paint = () => {
      frame = 0;
      if (!host || !host.isConnected) return;
      if (!allow()) { relax(); return; }
      const rect = host.getBoundingClientRect();
      /* 2–4px, clamped: a magnet that moves further reads as a glitch. */
      const dx = Math.max(-4, Math.min(4, ((sample[0] - rect.left) / Math.max(1, rect.width) - .5) * 8));
      const dy = Math.max(-4, Math.min(4, ((sample[1] - rect.top) / Math.max(1, rect.height) - .5) * 8));
      host.style.setProperty('--mag-x', `${dx.toFixed(1)}px`);
      host.style.setProperty('--mag-y', `${dy.toFixed(1)}px`);
      host.classList.add('is-magnetic');
    };

    const relax = () => {
      if (!host) return;
      host.classList.remove('is-magnetic');
      host.style.removeProperty('--mag-x');
      host.style.removeProperty('--mag-y');
    };

    document.addEventListener('pointermove', event => {
      if (event.pointerType !== 'mouse' || !allow()) return;
      const next = event.target.closest?.(magnets) || null;
      if (next !== host) { relax(); host = next; }
      if (!host) return;
      sample = [event.clientX, event.clientY];
      if (!frame) frame = requestAnimationFrame(paint);
    }, { passive: true });

    document.addEventListener('pointerleave', relax, { passive: true });
  }

  /* ---------- Signature motion wiring ------------------------------------- */

  /* 1+2. Beam and glow classes.
     The beam goes on the featured hero and the most urgent opportunity; the
     glow is attached to every card that can be hovered. Both are class-only
     here — the paint lives in motion.css. */
  function setupSurfaceEffects(scope) {
    const root = scope || document;
    for (const card of root.querySelectorAll('[data-motion-card]:not(.glow-edge)'))
      card.classList.add('glow-edge');
    const hero = root.getElementById?.('edition-lead') || (root.querySelector ? root.querySelector('#edition-lead') : null);
    if (hero && !hero.classList.contains('beam-ring')) hero.classList.add('beam-ring');
    const lead = (root.querySelector ? root.querySelector('#edition-lead-content') : null);
    if (lead && !lead.classList.contains('beam-ring')) lead.classList.add('beam-ring');
  }
  motion.setupSurfaceEffects = setupSurfaceEffects;

  /* 2. Cursor-tracking glow.
     One passive listener for the whole document, one rAF per frame, and the
     angle is derived with Math.atan2 from the pointer to the card's centre so
     the lit arc always faces the cursor. */
  function setupGlowTracking() {
    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    let host = null, frame = 0, sample = null;
    const paint = () => {
      frame = 0;
      if (!host || !host.isConnected) return;
      if (!allow()) { host.classList.remove('is-glowing'); return; }
      const rect = host.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      /* atan2 gives the direction from the card centre to the pointer. The
         conic gradient starts at 12 o'clock and runs clockwise, so convert
         screen coordinates into that frame. */
      const angle = (Math.atan2(sample[0] - cx, -(sample[1] - cy)) * 180 / Math.PI + 360) % 360;
      host.style.setProperty('--glow-angle', `${angle.toFixed(1)}deg`);
      host.classList.add('is-glowing');
    };
    const clear = () => {
      if (host) host.classList.remove('is-glowing');
    };
    document.addEventListener('pointermove', event => {
      if (event.pointerType !== 'mouse' || !allow()) return;
      const next = event.target.closest?.('.glow-edge') || null;
      if (next !== host) { clear(); host = next; }
      if (!host) return;
      sample = [event.clientX, event.clientY];
      if (!frame) frame = requestAnimationFrame(paint);
    }, { passive: true });
    document.addEventListener('pointerleave', clear, { passive: true });
  }

  /* 3. Sparks on the high-signal actions.
     A single delegated listener, so a thousand cards cost one registration. */
  function setupSparks() {
    // Capture before application handlers replace a saved card or its button.
    document.addEventListener('click', event => {
      const control = event.target.closest?.(
        '[data-save], [data-copy], [data-note-save], [data-idea-save], #theme, .trace-button, .cta, .edition-lead-wrap a[href]');
      if (!control || !allow()) return;
      motion.sparks?.(control, { x: event.clientX, y: event.clientY });
    }, { capture: true, passive: true });
  }

  /* 4. Live ticker.
     The track is built once from the lead headlines and the soonest deadlines,
     duplicated exactly, and the CSS animation translates the pair by 50% for a
     seamless RTL loop. Under reduced motion it is a plain horizontal scroller. */
  function buildTicker(items) {
    const host = document.getElementById('live-ticker');
    const track = host?.querySelector('.live-ticker-track');
    if (!host || !track) return;
    if (!items || !items.length) { host.hidden = true; return; }
    const make = (duplicate = false) => {
      const frag = document.createDocumentFragment();
      for (const item of items) {
        const a = document.createElement('a');
        a.className = 'live-ticker-item';
        if (duplicate) { a.setAttribute('aria-hidden', 'true'); a.tabIndex = -1; a.dataset.duplicate = ''; }
        a.dataset.kind = item.kind || 'news';
        if (item.id) a.dataset.open = item.id;
        a.href = item.href || '#';
        a.textContent = item.label;
        if (item.kind === 'opportunity') a.dataset.kind = 'opportunity';
        frag.append(a);
      }
      return frag;
    };
    track.replaceChildren(make(), make(true));
    /* Pace the loop to the content so a long list does not crawl. */
    const seconds = Math.max(26, Math.min(70, items.length * 5.5));
    host.style.setProperty('--ticker-duration', `${seconds}s`);
    host.hidden = false;
  }
  motion.buildTicker = buildTicker;

  /* 5. Pulse beam markup for the content-status module.
     Drawn as an inline SVG path (no data: URL, no CSP exception). */
  function setupPulseBeams(scope) {
    const root = scope || document;
    for (const host of root.querySelectorAll('[data-pulse-beam]:not([data-beam-ready]), .sadu-band:not(.sadu-band-footer):not([data-beam-ready])')) {
      host.dataset.beamReady = '';
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('class', 'pulse-beam');
      svg.setAttribute('viewBox', '0 0 240 40');
      svg.setAttribute('preserveAspectRatio', 'none');
      svg.setAttribute('aria-hidden', 'true');
      svg.setAttribute('focusable', 'false');
      /* One heartbeat line: a flat baseline with a QRS spike. */
      const d = 'M0 30 H62 l9 -18 l7 26 l8 -22 l6 14 H240';
      for (const cls of ['beam-rail', 'beam-head']) {
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', d);
        path.setAttribute('class', cls);
        path.setAttribute('pathLength', '426');
        svg.append(path);
      }
      host.append(svg);
    }
  }
  motion.setupPulseBeams = setupPulseBeams;

  /* 6. Scroll progress fallback for engines without scroll-driven animations.
     When the CSS timeline is supported the bar is driven by the compositor and
     this listener is not installed at all. */
  function setupProgressFallback() {
    const supported = CSS.supports('(animation-timeline: scroll()) and (animation-range: 0% 100%)');
    const bar = document.querySelector('.page-progress');
    if (!bar || supported) return;
    let ticking = false;
    const apply = () => {
      ticking = false;
      const max = document.documentElement.scrollHeight - innerHeight;
      const ratio = max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 0;
      bar.style.setProperty('--page-progress', ratio.toFixed(4));
    };
    addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(apply); } }, { passive: true });
    apply();
  }

  /* 7. Trace buttons get their arrow wrapped so it can glide. */
  function setupTraceButtons(scope) {
    const root = scope || document;
    for (const button of root.querySelectorAll('.trace-button')) {
      if (button.dataset.traceReady) continue;
      button.dataset.traceReady = '';
      for (const node of button.childNodes) {
        if (node.nodeType !== Node.TEXT_NODE) continue;
        const match = node.nodeValue.match(/[←→‹›<>»«]/);
        if (!match) continue;
        const span = document.createElement('span');
        span.className = 'trace-arrow';
        span.textContent = match[0];
        const before = node.nodeValue.slice(0, match.index);
        const after = node.nodeValue.slice(match.index + 1);
        node.nodeValue = before;
        button.insertBefore(span, node);
        node.nodeValue = after;
      }
    }
  }

  function setupSwipe() {
    let gesture = null, openCard = null, suppressedCard = null, suppressUntil = 0;
    function close(restoreFocus = false) {
      if (restoreFocus && openCard?.querySelector('.swipe-actions')?.contains(document.activeElement)) {
        openCard.querySelector('[data-open]')?.focus({ preventScroll: true });
      }
      openCard?.removeAttribute('data-swipe-open');
      openCard?.querySelector('.swipe-actions')?.remove();
      openCard = null;
    }
    function open(card) {
      if (openCard === card) return;
      close();
      const originalOpen = card.querySelector('[data-open]');
      const originalSave = card.querySelector('[data-save]');
      if (!originalOpen || !originalSave) return;
      const actions = document.createElement('div');
      actions.className = 'swipe-actions';
      actions.setAttribute('role', 'group');
      actions.setAttribute('aria-label', 'إجراءات البطاقة');
      const isSaved = originalSave.getAttribute('aria-pressed') === 'true';
      for (const [label, original] of [['التفاصيل', originalOpen], [isSaved ? 'إزالة الحفظ' : 'حفظ', originalSave]]) {
        const button = document.createElement('button');
        button.type = 'button';
        button.textContent = label;
        const activate = () => {
          if (openCard !== card) return;
          suppressedCard = card;
          suppressUntil = performance.now() + 340;
          close();
          original.focus({ preventScroll: true });
          original.click();
        };
        button.addEventListener('click', activate);
        let start;
        button.addEventListener('pointerdown', event => {
          if (event.pointerType === 'touch') start = { id: event.pointerId, x: event.clientX, y: event.clientY };
        });
        button.addEventListener('pointerup', event => {
          if (start?.id !== event.pointerId) return;
          const distance = Math.hypot(event.clientX - start.x, event.clientY - start.y);
          start = null;
          if (distance < 14) activate();
        });
        button.addEventListener('pointercancel', () => { start = null; });
        actions.append(button);
      }
      card.append(actions);
      card.setAttribute('data-swipe-open', '');
      openCard = card;
    }
    document.addEventListener('pointerdown', event => {
      const card = event.target.closest(cards);
      if (openCard && card !== openCard) close();
      if (event.pointerType !== 'touch' || !event.isPrimary || !card || event.target.closest('button,a,input,select')) return;
      gesture = { card, id: event.pointerId, x: event.clientX, y: event.clientY, distance: 0, dragging: false };
    }, { passive: true });
    document.addEventListener('pointermove', event => {
      if (gesture?.id !== event.pointerId) return;
      const { card, x, y } = gesture;
      const distance = event.clientX - x;
      const vertical = Math.abs(event.clientY - y);
      if (!gesture.dragging) {
        if (vertical > 12 && vertical > Math.abs(distance)) { gesture = null; return; }
        if (Math.abs(distance) < 12 || Math.abs(distance) < vertical * 1.35) return;
        if (distance < 0 && openCard !== card) { gesture = null; return; }
        gesture.dragging = true;
        try { card.setPointerCapture(event.pointerId); } catch { }
      }
      gesture.distance = distance;
      if (allow()) card.style.setProperty('--swipe-offset', `${Math.max(0, Math.min(distance * .25, 26))}px`);
    }, { passive: true });
    function finish(event) {
      if (gesture?.id !== event.pointerId) return;
      const { card, dragging, distance } = gesture;
      gesture = null;
      card.style.removeProperty('--swipe-offset');
      if (event.type === 'pointercancel' || !dragging) return;
      if (distance >= 43) open(card);
      if (distance <= -35 && openCard === card) close();
      suppressedCard = card;
      suppressUntil = performance.now() + 340;
    }
    document.addEventListener('pointerup', finish, { passive: true });
    document.addEventListener('pointercancel', finish, { passive: true });
    document.addEventListener('click', event => {
      if (event.target.closest('.swipe-actions')) return;
      if (event.detail && event.target.closest(cards) === suppressedCard && performance.now() < suppressUntil) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    }, true);
    document.addEventListener('keydown', event => { if (event.key === 'Escape') close(true); });
  }

  document.addEventListener('DOMContentLoaded', () => {
    /* Any dialog that opens gets the shared entrance. */
    document.addEventListener('nabdh:dialog-open', event => motion.openPanel(event.target));
    setupAmbient();
    setupPanelProgress();
    new MutationObserver(() => {
      setupPanelProgress(); setupNavMotion(); setupDialogs();
      setupSurfaceEffects(); setupPulseBeams(); setupTraceButtons();
    }).observe(document.body, { subtree: true, childList: true });
    setupDialogs();
    setupNavMotion();
    setupPointerGlow();
    setupRibbon();
    setupPressFeedback();
    setupMicroTilt();
    setupMagnetic();
    setupSurfaceEffects();
    setupGlowTracking();
    setupSparks();
    setupPulseBeams();
    setupProgressFallback();
    setupTraceButtons();
    setupSwipe();
    motion.watchReveal?.(document);
  });
})();
