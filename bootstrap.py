"""Install project dependencies on the first launch or after an update."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
requirements = root / 'requirements.txt'
stamp = Path(sys.prefix) / '.mathlink-dependencies'
if sys.prefix == sys.base_prefix:
    raise SystemExit('Please use Start.cmd or sh start.sh to create an isolated environment.')
if not stamp.exists() or stamp.read_bytes() != requirements.read_bytes():
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--only-binary=:all:',
                    '-r', str(requirements)], check=True)
    stamp.write_bytes(requirements.read_bytes())
