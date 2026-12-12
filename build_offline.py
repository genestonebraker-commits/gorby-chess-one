from pathlib import Path
from base64 import b64encode
from zipfile import ZipFile, ZIP_DEFLATED
import json, re

root = Path(__file__).resolve().parent
assets = root / 'offline-assets'
base = (root / 'development/click-preview/dist/Gorby Chess One - Private Playtest.html').read_text()
online_script = '<script defer src="https://cdn.jsdelivr.net/pyodide/v0.28.1/full/pyodide.js"></script>'
names = ('pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json')
runtime_scripts = []
for name in ('pyodide.asm.js', 'pyodide.js'):
    script = (assets / name).read_text()
    assert not re.search(r'</script', script, re.I), name
    runtime_scripts.append('<script>\n'+script+'\n</script>')
data = {name: b64encode((assets / name).read_bytes()).decode('ascii') for name in names}
loader = """<script>
const gorbyRuntimeURL = 'https://gorby-runtime.invalid/';
const gorbyAssets = JSON.parse(document.getElementById('gorby-runtime-assets').textContent);
const gorbyOriginalFetch = window.fetch.bind(window);
window.fetch = (input, options) => {
  const address = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
  if (!address.startsWith(gorbyRuntimeURL)) return gorbyOriginalFetch(input, options);
  const name = address.slice(gorbyRuntimeURL.length);
  if (!Object.hasOwn(gorbyAssets, name)) return Promise.resolve(new Response('', { status: 404 }));
  const bytes = Uint8Array.from(atob(gorbyAssets[name]), character => character.charCodeAt(0));
  return Promise.resolve(new Response(bytes, {headers: {'Content-Type': name.endsWith('.wasm') ? 'application/wasm' : 'application/octet-stream'}}));
};
</script>"""
inline = '<script type="application/json" id="gorby-runtime-assets">'+json.dumps(data,separators=(',',':'))+'</script>\n' + loader + '\n' + '\n'.join(runtime_scripts)
assert base.count(online_script) == 1
html = base.replace(online_script,inline).replace('indexURL:"https://cdn.jsdelivr.net/pyodide/v0.28.1/full/"','indexURL:gorbyRuntimeURL')
html = html.replace('This playtest needs the Python browser runtime. Check your internet connection, then reopen the file.', 'The built-in game could not start. Try opening this file in Edge or Chrome.')
html = html.replace('The first load needs an internet connection.', 'Starting the built-in offline game…')
dest = root / 'offline-playtest'
dest.mkdir(exist_ok=True)
name = 'Play Gorby Chess One.html'
(dest / name).write_text(html)
with ZipFile(dest/'Gorby Chess One - Offline Playtest 6.2.zip','w',ZIP_DEFLATED) as z:
    z.write(dest / name, name)
    for license_path in sorted(assets.glob('LICENSE-*.txt')):
        z.write(license_path, 'Third-party notices/' + license_path.name)
    z.writestr('Third-party notices/Source.txt', 'This public preview embeds the unmodified JavaScript and binary assets from Pyodide 0.28.1, under MPL 2.0 and the third-party terms of its dependencies. Pyodide sources: https://github.com/pyodide/pyodide/tree/0.28.1 . Original binary distribution: https://cdn.jsdelivr.net/pyodide/v0.28.1/full/ . Bundled Python source: https://www.python.org/downloads/source/ . The original Gorby Chess One code has a separate MIT-0 license.\n')
