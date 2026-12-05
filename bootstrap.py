"""Install binary wheels locally without pip temporary-directory ACL problems."""
import io, json, sys, urllib.request, zipfile
from pathlib import Path
target=Path(__file__).parent/'vendor'; target.mkdir(exist_ok=True)
for package in ('moderngl','glcontext','pygame-ce','pillow','pyrr','multipledispatch','imageio','imageio-ffmpeg'):
    data=json.load(urllib.request.urlopen('https://pypi.org/pypi/'+package+'/json'))
    candidates=[x for x in data['urls'] if x['filename'].endswith('.whl') and (('cp313' in x['filename'] and 'win_amd64' in x['filename']) or 'py3-none-any' in x['filename'] or 'py2.py3-none-any' in x['filename'] or ('py3-none-win_amd64' in x['filename']))]
    if not candidates: raise RuntimeError('No compatible wheel: '+package)
    entry=candidates[0]; print(entry['filename'],flush=True)
    blob=urllib.request.urlopen(entry['url']).read()
    import hashlib
    assert hashlib.sha256(blob).hexdigest()==entry['digests']['sha256']
    with zipfile.ZipFile(io.BytesIO(blob)) as z:z.extractall(target)
print('Local runtime ready:',target)
