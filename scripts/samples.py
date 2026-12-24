"""Regenerate the static playground from real local OCR results."""
from pathlib import Path
import json, sys
project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project))
from recognize import Engine
engine=Engine()
cases=[('微积分','desktop/lesson.png'), ('线性代数','demo/matrixpage.png'), ('多条公式','static/multi.png'), ('纯文字','demo/nofml.png')]
samples=[]
for name,filename in cases:
    out=engine.run((project/filename).read_bytes())
    parts=[{k:p[k] for k in ['kind','box','tex','warning']} for p in out['parts']]
    print(name,[(x['kind'],x['tex']) for x in parts])
    samples.append(dict(name=name,src=filename,parts=parts))
(project/'demo/samples.js').write_text('const samples = '+json.dumps(samples,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
