"""Fetch only the four public Pix2Text artifacts, verify, then prepare the decoder."""
from hashlib import file_digest
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import requests

ROOT = Path(__file__).resolve().parent
DIR = ROOT / 'models'
HASH = {Path(name).name: digest for digest,name in
        (s.split() for s in (ROOT/'models.sha256').read_text().splitlines())}
ORIGINAL = '917deb98e91a0453c5f234f58a0f32f9fb037de8527c7eb4ed394daf9e692f2a'


def matches(path, digest):
    if not path.is_file():
        return False
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()==digest


def fetch(name,digest):
    dest = DIR/name
    if matches(dest,digest):
        return
    repo = 'pix2text-mfd-1.5' if name.startswith('pix2text-mfd') else 'pix2text-mfr-1.5'
    url=f'https://huggingface.co/breezedeus/{repo}/resolve/main/{name}'
    print('Downloading',name,flush=True)
    with tempfile.TemporaryDirectory(dir=DIR) as tmp:
        part=Path(tmp)/name
        with requests.get(url,stream=True,timeout=(15,120)) as resp:
            resp.raise_for_status()
            with part.open('wb') as f:
                for buf in resp.iter_content(1024*256):
                    f.write(buf)
        if not matches(part,digest):
            raise RuntimeError('Checksum mismatch: '+name)
        part.replace(dest)


def prepare():
    DIR.mkdir(exist_ok=True)
    for name,digest in HASH.items():
        if name not in ('kv.onnx','decoder.onnx'):
            fetch(name,digest)
    if not all(matches(DIR/n,HASH[n]) for n in ('decoder.onnx','kv.onnx')):
        fetch('decoder_model.onnx',ORIGINAL)
        with tempfile.TemporaryDirectory(dir=DIR) as tmp:
            src=Path(tmp)/'decoder_model.onnx'
            shutil.copyfile(DIR/src.name,src)
            subprocess.run([sys.executable,str(ROOT/'scripts/optimize.py'),str(src)],check=True)
            for name in ('decoder.onnx','kv.onnx'):
                new=src.with_name(name)
                if not matches(new,HASH[name]):
                    raise RuntimeError('Generated model mismatch: '+name)
                new.replace(DIR/name)
    print('Models ready.')


if __name__=='__main__':
    prepare()
