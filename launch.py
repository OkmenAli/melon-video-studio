"""Interactive local launcher. No credential persistence, no paid services."""
from pathlib import Path
import getpass
import json
import os
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlencode

from studio import Blocked, Voice, read, inroot, web_bytes

FOLDER = 'Melon Video Studio'
REQUIRED = ('Requests', 'Actions', 'Review', 'Completed', 'Failed', 'Receipts')
ROOT = Path(__file__).resolve().parent

def is_shared(p):
    return p.is_dir() and all((p / d).is_dir() for d in REQUIRED)

def find_shared(candidates):
    matches = []
    for p in candidates:
        if is_shared(p) and p.resolve() not in matches:
            matches.append(p.resolve())
    return matches

def candidates():
    home = Path.home()
    yield home / 'Google Drive' / 'My Drive' / FOLDER
    yield home / 'Google Drive' / FOLDER
    if os.name == 'nt':
        for drive in 'DEFGHIJKLMNOPQRSTUVWXYZ':
            yield Path(f'{drive}:\\My Drive') / FOLDER
    else:
        yield home / 'My Drive' / FOLDER

def local_setup():
    if sys.version_info < (3, 11):
        raise Blocked('Python 3.11 or newer is required')
    for cmd in ('ffmpeg', 'ffprobe'):
        if not shutil.which(cmd):
            raise Blocked(f'{cmd} was not found in PATH. Use your existing installation.')
    choices = find_shared(candidates())
    if len(choices) == 1:
        shared = choices[0]
    else:
        shared = Path(input('Paste the local Google Drive Melon Video Studio folder path: ').strip().strip('"')).expanduser()
    if not is_shared(shared):
        raise Blocked('Drive folder not found or missing the six subfolders. Check Drive for Desktop sync.')
    if input(f'Use this dedicated folder: {shared}? [Y/n] ').strip().lower() not in ('', 'y', 'yes'):
        raise Blocked('Folder not confirmed')
    private = Path.home() / 'MelonStudioPrivate'
    private.mkdir(exist_ok=True)
    if private.resolve().is_relative_to(shared.resolve()) or shared.resolve().is_relative_to(private.resolve()):
        raise Blocked('Private runtime must be separate from Google Drive')
    cfg = private / 'config.local.json'
    if not cfg.exists():
        shutil.copyfile(ROOT / 'config.example.json', cfg)
    config = read(cfg)
    logo = private / config.get('brand_logo', 'logo.png')
    if not logo.is_file():
        supplied = Path(input('Paste the path to the official Melon logo PNG: ').strip().strip('"')).expanduser()
        if supplied.suffix.lower() != '.png' or not supplied.is_file():
            raise Blocked('Official PNG logo required')
        # Copy only to the private runtime, never overwrite an existing asset.
        if config.get('brand_logo', 'logo.png') != 'logo.png':
            raise Blocked('Use configured brand logo path in private runtime')
        shutil.copyfile(supplied, logo)
    inroot(private, config.get('brand_logo', 'logo.png'))
    if not os.environ.get('PIXABAY_API_KEY'):
        os.environ['PIXABAY_API_KEY'] = getpass.getpass('Existing Pixabay API key (hidden, not saved): ').strip()
    if not os.environ.get('PIXABAY_API_KEY'):
        raise Blocked('Pixabay key missing')
    # Small read-only request, no video download, no credit purchase.
    response = json.loads(web_bytes('https://pixabay.com/api/videos/?' + urlencode({
        'key': os.environ['PIXABAY_API_KEY'], 'q': 'apple', 'video_type': 'film',
        'safesearch': 'true', 'per_page': 3}), 1_000_000))
    if not isinstance(response.get('hits'), list):
        raise Blocked('Pixabay did not return a video search result')
    print('Pixabay API: OK')
    with tempfile.TemporaryDirectory(dir=private) as d:
        sample = Path(d) / 'voice-check.wav'
        Voice(config).synth('Melon studio local voice check.', sample)
        if not sample.is_file() or sample.stat().st_size < 1000:
            raise Blocked('Voice preflight returned no usable audio')
    print('Local Kokoro voice: OK')
    return shared, private

def main():
    try:
        shared, private = local_setup()
        print('Starting Melon production worker. Keep this window open.')
        return subprocess.call([sys.executable, str(ROOT / 'studio.py'), '--shared', str(shared), '--private', str(private), 'worker'])
    except KeyboardInterrupt:
        print('Stopped.')
        return 130
    except Exception as exc:
        # Provider exceptions may contain secret URLs: never print untrusted errors.
        print('Setup blocked: ' + (str(exc) if isinstance(exc, Blocked) else type(exc).__name__), file=sys.stderr)
        return 2
    finally:
        os.environ.pop('PIXABAY_API_KEY', None)

if __name__ == '__main__':
    sys.exit(main())
