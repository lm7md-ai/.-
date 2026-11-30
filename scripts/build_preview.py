"""Generate a single-file offline preview (does not live-update)."""
import base64
import hashlib
import re
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
html=(ROOT/'site/index.html').read_text(encoding='utf8')
# Inline every stylesheet the page loads, in the same order, so a new layer cannot
# be added to the site and silently omitted here. controls.css and archetypes.css
# carry most of the interface and were missing, which is why an exported preview
# looked untouched.
STYLESHEETS=('site/assets/theme.css','site/styles.css','site/assets/motion.css',
             'site/assets/experience.css','site/assets/controls.css','site/assets/archetypes.css')
css='\n'.join((ROOT/path).read_text(encoding='utf8') for path in STYLESHEETS)
art = base64.b64encode((ROOT/'site/assets/riyadh-guide.webp').read_bytes()).decode('ascii')
css = css.replace('./assets/riyadh-guide.webp', 'data:image/webp;base64,'+art)
css = css.replace('./riyadh-guide.webp', 'data:image/webp;base64,'+art)
skyline=base64.b64encode((ROOT/'site/assets/najdi-skyline.webp').read_bytes()).decode('ascii')
html=html.replace('src="./assets/najdi-skyline.webp"','src="data:image/webp;base64,'+skyline+'"')
theme=(ROOT/'site/assets/theme.js').read_text(encoding='utf8')
interactions=(ROOT/'site/assets/interactions.js').read_text(encoding='utf8')
ideas=(ROOT/'site/ideas.js').read_text(encoding='utf8')
app=(ROOT/'site/app.js').read_text(encoding='utf8')
feed=(ROOT/'site/data/feed.json').read_text(encoding='utf8')
def csp_hash(text):
    digest = hashlib.sha256(text.encode("utf8")).digest()
    return "'sha256-" + base64.b64encode(digest).decode("ascii") + "'"


# Authorize only the exact embedded scripts and stylesheet in the offline export.
html = html.replace("script-src 'self';", "script-src " + " ".join(map(csp_hash, (theme, interactions, ideas, app))) + ";")
html = html.replace("style-src 'self' ", "style-src " + csp_hash(css) + " ")
html = html.replace("img-src 'self' https:;", "img-src data: https:;")
html = re.sub(r'  <link rel="stylesheet" href="https://fonts.googleapis.com/[^"]+">\n', "", html)
html = re.sub(r'  <link rel="preload" as="font" href="\./assets/fonts/[^"]+"[^>]*>\n', "", html)
html = html.replace('<link rel="stylesheet" href="./assets/fonts.css">', '')
html = html.replace('<link rel="stylesheet" href="./assets/theme.css">', '')
html = html.replace('<link rel="stylesheet" href="./assets/motion.css">', '')
html = html.replace('<link rel="stylesheet" href="./assets/experience.css">', '')
html = html.replace('<link rel="stylesheet" href="./assets/controls.css">', '')
html = html.replace('<link rel="stylesheet" href="./assets/archetypes.css">', '')
html = html.replace('<link rel="stylesheet" href="./styles.css">', '<style>'+css+'</style>')
html = html.replace('<script src="./assets/theme.js"></script>', '<script>'+theme+'</script>')
html = html.replace('<script defer src="./assets/interactions.js"></script>', '')
html = html.replace('<script type="module" src="./site-search.mjs"></script>', '')
html = re.sub(r'<button id="global-search"[^>]*>.*?</button>', '', html)
html = re.sub(r'<p id="edition-availability">.*?</p>', '', html)
html = html.replace('href="./opportunities/', 'href="https://lm7md-ai.github.io/.-/opportunities/')
html=html.replace('  <script defer src="./ideas.js"></script>','')
html=html.replace('  <script defer src="./assets/snapshots.js"></script>','')
html=html.replace('  <script defer src="./app.js"></script>','')
html=html.replace('href="./assets/favicon.svg"','href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 64 64\'%3E%3Crect width=\'64\' height=\'64\' rx=\'16\' fill=\'%230c1521\'/%3E%3C/svg%3E"')
extras = ''
for filename, tag in [('research','bootstrapResearch'),('editorial','bootstrapEditorial'),('status','bootstrapStatus'),('library','bootstrapLibrary')]:
    path=ROOT/'site/data'/f'{filename}.json'
    if path.exists():
        data=path.read_text(encoding='utf8').replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
        extras += f'<script id="{tag}" type="application/json">{data}</script>\n'
inline = feed.replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
html=html.replace('</body>',f'{extras}<script id="bootstrapData" type="application/json">{inline}</script>\n<script>{interactions}</script>\n<script>{ideas}</script>\n<script>{app}</script>\n</body>')
output=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'nabdh-offline-preview.html'
output.write_text(html,encoding='utf8')
print(output,len(html),'bytes')
