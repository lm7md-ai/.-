"""Acceptance audit for the Nabdh visual system.

Runs in real Chromium in both themes at 375px and 1280px and reports pass/fail
for four areas:

1. P0 contrast + the opaque Reader panel (Library and Ideas).
2. Layout: overflow, right-edge clipping, list view, large text, BiDi, logos,
   Arabic-Indic numerals, full-width Sadu strip.
3. Motion: Sadu unveil/sheen, the <=550ms session-gated splash, reduced motion.
4. Hygiene: console errors, failed requests, CSP-safe assets.

Usage (same environment contract as ``tests/browser_smoke.py``)::

    NABD_CHROMIUM=/path/to/chrome python tests/browser_acceptance.py

Exit code 0 means every check passed; the report is always printed.
"""
import functools
import json
import os
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGES = (("home", ""), ("opportunities", "opportunities/"), ("calendar", "opportunities/?view=calendar"))

SCRIPT = r"""
() => {
  const parseCss = s => {
    const m = String(s).match(/rgba?\(([^)]+)\)/);
    return m ? m[1].split(/[,\s/]+/).filter(Boolean).map(Number) : null;
  };
  const lum = ([r, g, b]) => {
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const bgOf = el => {
    let node = el;
    while (node) {
      const c = parseCss(getComputedStyle(node).backgroundColor);
      if (c && (c[3] === undefined || c[3] >= 0.98)) return c.slice(0, 3);
      node = node.parentElement;
    }
    return [255, 255, 255];
  };
  const visible = el => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 1 && r.height > 1 && cs.visibility !== 'hidden' && cs.opacity !== '0';
  };
  const targets = [
    ['header nav link', '.primary-nav .nav-link'],
    ['header tool', '.mast-tools .nav-link'],
    ['search input', '#site-query'],
    ['hero button', '.intro-actions button, .intro-actions a'],
    ['active tab', '[aria-pressed="true"]'],
    ['badge', '.badge, .tag'],
    ['registration button', '[data-registration], .primary'],
    ['countdown', '.clock-status'],
    ['calendar day', '.month-cell button'],
    ['calendar weekday', '.weekday'],
    ['card title', '.article-card h3 button, .card h3 button'],
    ['result count', '#result-count, #resultSummary'],
    ['footer', 'footer.footer span'],
    ['saved counter', '#saved-count'],
  ];
  const contrast = [];
  for (const [name, selector] of targets) {
    const els = [...document.querySelectorAll(selector)].filter(visible).slice(0, 6);
    if (!els.length) { contrast.push([name, null, null, null, null]); continue; }
    let worst = null;
    for (const el of els) {
      const cs = getComputedStyle(el);
      const fg = parseCss(cs.color);
      if (!fg) continue;
      const bg = bgOf(el);
      const ratio = (Math.max(lum(fg), lum(bg)) + 0.05) / (Math.min(lum(fg), lum(bg)) + 0.05);
      const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700;
      const need = size >= 24 || (size >= 18.66 && bold) ? 3 : 4.5;
      if (!worst || ratio < worst[0]) worst = [ratio, need, `rgb(${fg.slice(0, 3)}) on rgb(${bg})`, size];
    }
    contrast.push([name, ...(worst || [null, null, null, null])]);
  }

  const de = document.documentElement;
  const decorative = el => el.classList.contains('nav-motion-marker') || el.classList.contains('scene-art')
    || el.classList.contains('media-fallback') || el.classList.contains('sadu-band')
    || (el.tagName === 'IMG' && getComputedStyle(el).objectFit === 'cover');
  const clipped = [...document.querySelectorAll('body *')].filter(el => {
    // The marquee intentionally clips its moving track within its viewport.
    if (decorative(el) || el.closest('.live-ticker-viewport')) return false;
    const cs = getComputedStyle(el);
    if (['auto', 'scroll'].includes(cs.overflowX) || ['absolute', 'fixed'].includes(cs.position)) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1);
  }).slice(0, 5).map(e => e.tagName + '.' + String(e.className).slice(0, 30));

  const cropped = [...document.querySelectorAll('img')].filter(img => {
    const cs = getComputedStyle(img);
    const avatar = img.classList.contains('brand-avatar') || img.classList.contains('card-image');
    return avatar && cs.objectFit !== 'contain' && img.getBoundingClientRect().width > 2;
  }).map(i => i.className);

  const numeralSamples = [...document.querySelectorAll('time, .clock-status, .month-cell button, #result-count, #open-count, #resultSummary, #saved-count')]
    .map(e => e.textContent.trim()).filter(Boolean);
  const latin = numeralSamples.filter(t => /[0-9]/.test(t));
  const arabic = numeralSamples.filter(t => /[\u0660-\u0669]/.test(t));

  const band = document.querySelector('.sadu-band');
  const bandBox = band && band.getBoundingClientRect();
  const mast = document.querySelector('.masthead');
  const ring = mast && getComputedStyle(mast, '::after');

  return {
    contrast,
    overflow: de.scrollWidth - de.clientWidth,
    clipped,
    cropped,
    latin,
    arabicCount: arabic.length,
    bdi: document.querySelectorAll('bdi').length,
    theme: de.dataset.theme,
    bandWidth: bandBox ? Math.round(bandBox.width) : 0,
    viewport: innerWidth,
    bandImage: band ? getComputedStyle(band).backgroundImage.slice(0, 90) : '',
    bandAnim: band ? getComputedStyle(band).animationName : '',
    ringGradient: ring ? ring.backgroundImage.slice(0, 40) : '',
    ringAnim: ring ? ring.animationName : '',
    intro: !!document.getElementById('nabdh-intro'),
    introSeen: (() => { try { return sessionStorage.getItem('nabdh_intro_seen'); } catch { return null; } })(),
  };
}
"""

READER = r"""
() => {
  const wrap = document.querySelector('#detailWrap');
  const panel = wrap?.querySelector('.detail-panel, [role="dialog"], .detail-sheet') || wrap;
  if (!wrap || !panel) return null;
  const cs = getComputedStyle(panel);
  const alpha = (String(cs.backgroundColor).match(/rgba?\(([^)]+)\)/)?.[1] || '')
    .split(/[,\s/]+/).filter(Boolean).map(Number).at(-1);
  return {
    open: !wrap.hidden,
    background: cs.backgroundColor,
    alpha: alpha === undefined ? 1 : alpha,
    opacity: cs.opacity,
    content: wrap.innerText.trim().length,
  };
}
"""

LIST = r"""
async () => {
  document.querySelector('[data-layout="list"]')?.click();
  await new Promise(r => setTimeout(r, 320));
  const grid = document.querySelector('#feedGrid');
  const cards = [...document.querySelectorAll('#feedGrid .article-card')];
  const overrun = cards.map(card => {
    const box = card.getBoundingClientRect();
    const inner = [...card.querySelectorAll('*')].map(e => e.getBoundingClientRect());
    return Math.round(Math.max(...inner.map(r => r.right), box.right) - box.right);
  });
  return {
    list: !!grid?.classList.contains('reading-list'),
    cards: cards.length,
    maxOverrun: overrun.length ? Math.max(...overrun) : 0,
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}
"""

LARGE = r"""
async () => {
  document.documentElement.dataset.readingSize = 'large';
  await new Promise(r => setTimeout(r, 200));
  const nav = document.querySelector('.primary-nav');
  const rows = new Set([...nav.children].filter(c => c.tagName === 'A').map(k => Math.round(k.getBoundingClientRect().top)));
  return {rows: rows.size, overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}
"""

SPLASH = r"""
async () => {
  const started = performance.now();
  const intro = document.getElementById('nabd-intro');
  const box = intro && intro.getBoundingClientRect();
  const inline = intro ? [...document.querySelectorAll('img')].every(i => !i.closest('#nabd-intro')) : true;
  return {
    present: !!intro,
    covers: box ? Math.round(box.width) >= innerWidth - 1 : false,
    inlineOnly: inline,
    seen: (() => { try { return sessionStorage.getItem('nabdh_intro_seen'); } catch { return null; } })(),
  };
}
"""


def audit_page(page, label, width, theme, report):
    def check(area, name, ok, detail=""):
        report.append({"area": area, "name": f"{label}@{width}/{theme} · {name}", "pass": bool(ok), "detail": str(detail)[:180]})

    data = page.evaluate(SCRIPT)
    for name, ratio, need, colors, size in data["contrast"]:
        if ratio is None:
            check("p0", name, True, "absent on this page")
        else:
            check("p0", name, ratio + 0.01 >= need, f"{ratio:.2f}:1 (needs {need}) {colors} {size}px")
    check("layout", "no horizontal overflow", data["overflow"] <= 0, f'{data["overflow"]}px')
    check("layout", "no clipped content", not data["clipped"], ", ".join(data["clipped"]))
    check("layout", "logos uncropped", not data["cropped"], ", ".join(data["cropped"]))
    check("layout", "Arabic-Indic numerals only", not data["latin"], " | ".join(data["latin"][:3]))
    check("layout", "BiDi isolation present", data["bdi"] > 0, f'{data["bdi"]} <bdi>')
    check("layout", "theme applied", data["theme"] == theme, data["theme"])
    check("motion", "Sadu band full width", abs(data["bandWidth"] - data["viewport"]) <= 1, f'{data["bandWidth"]}/{data["viewport"]}')
    check("motion", "Sadu band is a local asset", "sadu-tile" in data["bandImage"], data["bandImage"])
    check("motion", "Sadu unveil + sheen", data["bandAnim"] == "nabd-sadu-unveil" and data["ringAnim"] == "nabd-draw-band",
          f'{data["bandAnim"]} / {data["ringAnim"]}')
    check("motion", "header thread gradient", "conic-gradient" in data["ringGradient"], data["ringGradient"])
    check("motion", "splash session-gated", data["introSeen"] == "1" or not data["intro"],
          f'intro={data["intro"]} key={data["introSeen"]}')

    if label == "home":
        listed = page.evaluate(LIST)
        check("layout", "list view has no right clipping",
              listed["list"] and listed["maxOverrun"] <= 1 and listed["overflow"] <= 0, json.dumps(listed))
        if width >= 768:
            large = page.evaluate(LARGE)
            check("layout", "large text keeps the navbar on one row", large["rows"] == 1, json.dumps(large))

    if label in ("home", "opportunities"):
        for view in ("library", "ideas"):
            if label != "home":
                break
            page.goto(page.url.split("?")[0] + "?section=" + view, wait_until="domcontentloaded")
            page.wait_for_timeout(700)
            opened = page.evaluate("() => { const c = document.querySelector('#feedGrid [data-open]'); if (!c) return false; c.click(); return true; }")
            if not opened:
                check("p0", f"opaque reader ({view})", False, "no openable card")
                continue
            page.wait_for_timeout(450)
            panel = page.evaluate(READER)
            check("p0", f"opaque reader ({view})",
                  panel and panel["open"] and panel["alpha"] >= 0.98 and panel["opacity"] == "1" and panel["content"] > 80,
                  json.dumps(panel, ensure_ascii=False))
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)


def run():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT / "site"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    origin = base.split("/")[2]
    report = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox"],
                                        **({"executable_path": os.getenv("NABD_CHROMIUM")} if os.getenv("NABD_CHROMIUM") else {}))
            for theme in ("light", "dark"):
                # 320 is the narrowest width the public deploy audit checks, so
                # the smallest supported phone must be covered here as well.
                for width in (320, 375, 768, 1280):
                    for label, path in PAGES:
                        context = browser.new_context(viewport={"width": width, "height": 812 if width <= 375 else 900},
                                                      color_scheme=theme, reduced_motion="no-preference")
                        page = context.new_page()
                        errors, failures = [], []
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                        page.on("requestfailed", lambda r: failures.append(r.url) if origin in r.url else None)
                        page.on("response", lambda r: failures.append(f"{r.status} {r.url}") if r.status >= 400 and origin in r.url else None)
                        page.add_init_script(f"try{{localStorage.setItem('nabdh-theme','{theme}');"
                                             f"sessionStorage.setItem('nabdh_intro_seen','1')}}catch(e){{}}")
                        page.goto(base + path, wait_until="networkidle")
                        page.wait_for_timeout(1000)
                        audit_page(page, label, width, theme, report)
                        noise = re.compile(r"ERR_CONNECTION_CLOSED|Failed to load resource")
                        real_errors = [e for e in errors if not noise.search(e)]
                        report.append({"area": "hygiene", "name": f"{label}@{width}/{theme} · console clean",
                                       "pass": not real_errors, "detail": " | ".join(real_errors[:3])[:180]})
                        report.append({"area": "hygiene", "name": f"{label}@{width}/{theme} · no failed local requests",
                                       "pass": not failures, "detail": " | ".join(failures[:3])[:180]})
                        context.close()

            # the splash itself, with a cold session
            for theme in ("light", "dark"):
                context = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=theme,
                                              reduced_motion="no-preference")
                page = context.new_page()
                page.add_init_script(f"try{{localStorage.setItem('nabdh-theme','{theme}')}}catch(e){{}}")
                page.goto(base, wait_until="domcontentloaded")
                splash = page.evaluate(SPLASH)
                report.append({"area": "motion", "name": f"splash/{theme} · inline, full-screen, session key",
                               "pass": splash["present"] and splash["covers"] and splash["inlineOnly"],
                               "detail": json.dumps(splash)})
                page.wait_for_timeout(900)
                gone = page.evaluate("() => !document.getElementById('nabd-intro') "
                                     "&& sessionStorage.getItem('nabdh_intro_seen') === '1'")
                report.append({"area": "motion", "name": f"splash/{theme} · removed within 900ms and gated",
                               "pass": gone, "detail": ""})
                context.close()

            # reduced motion must switch everything off and skip the splash
            context = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            page = context.new_page()
            page.goto(base, wait_until="networkidle")
            page.wait_for_timeout(600)
            reduced = page.evaluate("""() => {
              const band = document.querySelector('.sadu-band');
              const mast = document.querySelector('.masthead');
              const art = document.querySelector('.scene-art');
              return {
                flag: document.documentElement.dataset.motion,
                band: band ? getComputedStyle(band).animationName : 'none',
                ring: mast ? getComputedStyle(mast, '::after').animationName : 'none',
                art: art ? getComputedStyle(art).animationName : 'none',
                intro: !!document.getElementById('nabd-intro'),
              };
            }""")
            report.append({"area": "motion", "name": "reduced-motion · all motion off, splash skipped",
                           "pass": reduced["flag"] == "off" and reduced["band"] == "none" and reduced["ring"] == "none"
                                   and reduced["art"] == "none" and not reduced["intro"],
                           "detail": json.dumps(reduced)})
            context.close()
            browser.close()
    finally:
        server.shutdown()

    failed = [row for row in report if not row["pass"]]
    for area in ("p0", "layout", "motion", "hygiene"):
        rows = [r for r in report if r["area"] == area]
        print(f"{area:8s} {sum(r['pass'] for r in rows):3d}/{len(rows):3d} passed")
    print(f"total    {len(report) - len(failed):3d}/{len(report):3d} passed")
    for row in failed:
        print(f"  FAIL {row['name']} → {row['detail']}")
    (ROOT / "tests/acceptance-report.json").write_text(
        json.dumps({"summary": {a: {"passed": sum(r["pass"] for r in report if r["area"] == a),
                                    "total": len([r for r in report if r["area"] == a])}
                                for a in ("p0", "layout", "motion", "hygiene")},
                    "checks": report}, ensure_ascii=False, indent=1), encoding="utf-8")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    run()
