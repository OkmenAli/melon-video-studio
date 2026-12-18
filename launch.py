"""Interactive local launcher. No credential persistence, no paid services."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

from studio import Blocked, read, inroot
from hyperframes_render import cli_paths, hf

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
    original=Path.home()/"Projects"/"melon-video-studio"
    reference_logo=original/"NanoWater"/"assets"/"melon.png"
    if reference_logo.is_file():
        # Source from the actual recovered Reel, not a guessed logo path.
        logo=private/"original-logo.png"
        shutil.copyfile(reference_logo,logo)
        if config.get("brand_logo")!="original-logo.png":
            config["brand_logo"]="original-logo.png"
            from studio import atomic
            atomic(cfg,config)
    else:
        logo=private/config.get("brand_logo","logo.png")
        if not logo.is_file():
            supplied=Path(input("Paste the official Melon logo PNG path: ").strip().strip('"')).expanduser()
            if supplied.suffix.lower()!=".png" or not supplied.is_file():
                raise Blocked("Official PNG logo required")
            if config.get("brand_logo","logo.png")!="logo.png":
                raise Blocked("Use the configured logo path in private runtime")
            shutil.copyfile(supplied,logo)
    inroot(private,config.get("brand_logo","logo.png"))
    if not (original/"NanoWater"/"index.html").is_file():
        raise Blocked("Original HyperFrames studio not found at ~/Projects/melon-video-studio. Do not delete or move the original project.")
    print("Original studio found. Leaving all existing projects and assets untouched.")
    try:
        cli_paths()
    except Blocked:
        npm=shutil.which("npm.cmd" if os.name=="nt" else "npm")
        if not npm: raise Blocked("Node/npm not found; use existing HyperFrames tools")
        print("Preparing pinned free HyperFrames/GSAP dependencies in the separate queue repository. No paid API.")
        cmd=[npm,"install","--no-audit","--no-fund"]
        if os.name=="nt": cmd=["cmd.exe","/d","/c","npm.cmd","install","--no-audit","--no-fund"]
        if subprocess.call(cmd,cwd=ROOT): raise Blocked("Free HyperFrames package setup failed")
        cli_paths()
    hf(["doctor"], ROOT)
    print("HyperFrames: OK. No API key or default voice required.")
    print("Only curated HyperFrames requests are accepted.")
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

if __name__ == '__main__':
    sys.exit(main())

