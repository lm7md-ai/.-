#!/usr/bin/env python3
"""Keep the global header and footer identical on every published page.

The single source is ``site/data/shell.json``. Each page marks the region it
lets the generator own with a pair of HTML comments::

    <!-- nabdh:shell:header:start -->
    ...
    <!-- nabdh:shell:header:end -->

``python3 scripts/build_shell.py`` rewrites those regions in place.
``--check`` fails instead of writing, so CI catches a drifted header or footer.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "site/data/shell.json"
PAGES = {
    "site/index.html": {"prefix": "./", "active": "الأخبار", "search": True},
    # the directory keeps its own counter on the tab row, so the shell omits it
    "site/opportunities/index.html": {"prefix": "../", "active": "الفرص السعودية", "search": True, "savedCounter": False},
}


def load_shell():
    return json.loads(SHELL.read_text(encoding="utf-8"))


# The saved counter is a shell-level affordance. Pages that already own a
# #saved-count (the opportunities directory keeps one on its own tab row) pass
# include_counter=False so the document never carries a duplicate id.
COUNTER = '<span class="motion-counter" id="saved-count" aria-hidden="true"></span>'


def resolve(href, prefix):
    """Make a shell link work from any depth in the site.

    shell.json stores site-root-relative hrefs (``./`` and ``?section=library``)
    because that is how they read from the home page. A page one level down
    needs ``../`` in front, or the browser resolves the link against
    ``/opportunities/`` and the reader is trapped in the directory.
    """
    if href.startswith("?") or href.startswith("#"):
        return prefix + href
    if href.startswith("./"):
        return prefix + href[2:]
    return href


def nav_links(shell, active, prefix, include_counter=True):
    parts = []
    for entry in shell["nav"]:
        attrs = [f'href="{resolve(entry["href"], prefix)}"', 'class="nav-link"']
        if entry.get("nav"):
            attrs.append(f'data-nav="{entry["nav"]}"')
        if entry["label"] == active:
            attrs.append('aria-current="page"')
        label = entry["label"]
        if entry.get("counter") and include_counter:
            label = f"{label} {COUNTER}"
        parts.append(f'<a {" ".join(attrs)}>{label}</a>')
    return parts


def header(shell, prefix, active, include_search=True, include_counter=True):
    nav = "\n            ".join(nav_links(shell, active, prefix, include_counter))
    search = ('<button id="global-search" type="button" class="nav-link search-trigger" '
              'aria-haspopup="dialog">ابحث في نَبض <kbd dir="ltr">Ctrl K</kbd></button>') if include_search else ""
    tools = [search,
             '<button id="theme" type="button" class="nav-link">'
             '<span class="theme-glyph" aria-hidden="true"></span>'
             '<span class="theme-label">المظهر الداكن</span></button>',
             '<button id="reading-settings" type="button" class="nav-link" aria-label="إعدادات القراءة">الإعدادات</button>']
    return f"""<header class="masthead">
      <div class="container masthead-inner">
        <a href="{prefix}" class="brand" id="brandHome" aria-label="نبض، الصفحة الرئيسية">نَبض<span class="pulse-dot" aria-hidden="true"></span><small>مرصد التقنية</small></a>
        <nav class="primary-nav" aria-label="أقسام نبض">
            {nav}
          <span class="nav-motion-marker" aria-hidden="true" hidden></span>
        </nav>
        <div class="mast-tools">{"".join(tools)}</div>
        <span class="sadu-band" aria-hidden="true"></span>
      </div>
    </header>"""


def footer(shell, prefix):
    meta = shell["footer"]
    return f"""<footer class="footer" data-reveal-on-scroll>
      <span class="sadu-band sadu-band-footer" aria-hidden="true"></span>
      <span>{meta["copyright"]}</span>
      <span>{meta["timezone"]} · {meta["review"]}</span>
    </footer>"""


def render_page(path, config, shell):
    raw = path.read_text(encoding="utf-8")
    blocks = {
        "header": header(shell, config["prefix"], config["active"], config["search"],
                         config.get("savedCounter", True)),
        "footer": footer(shell, config["prefix"]),
    }
    for name, markup in blocks.items():
        pattern = re.compile(
            r"(<!-- nabdh:shell:" + name + r":start -->).*?(<!-- nabdh:shell:" + name + r":end -->)",
            re.S,
        )
        if not pattern.search(raw):
            raise SystemExit(f"{path}: missing nabdh:shell:{name} markers")
        raw = pattern.sub(lambda m: f"{m.group(1)}\n{markup}\n<!-- nabdh:shell:{name}:end -->", raw)
    return raw


def build(check=False):
    shell = load_shell()
    drifted = []
    for name, config in PAGES.items():
        path = ROOT / name
        current = path.read_text(encoding="utf-8")
        updated = render_page(path, config, shell)
        if current == updated:
            continue
        if check:
            drifted.append(name)
        else:
            path.write_text(updated, encoding="utf-8")
    if check and drifted:
        raise SystemExit("shell drifted from site/data/shell.json: " + ", ".join(drifted))
    return [name for name in PAGES]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail instead of writing when a page drifted")
    args = parser.parse_args()
    print(json.dumps({"pages": build(check=args.check), "checked": args.check}, ensure_ascii=False))
