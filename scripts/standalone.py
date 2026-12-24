"""Package index.html, sample captures, fonts and scripts into one offline file."""
from pathlib import Path
import re,base64,sys
root=Path(__file__).resolve().parents[1]
def read(path):
    return (root/path).read_text(encoding='utf-8')
def url(file,mime):
    return 'data:'+mime+';base64,'+base64.b64encode((root/file).read_bytes()).decode()
def stylesheet(m):
    name=m[1]
    css=read(name)
    if 'katex' in name:
        css=re.sub(r'url\((fonts/[^)]+\.woff2)\) format\("woff2"\),url\([^)]+\) format\("woff"\),url\([^)]+\) format\("truetype"\)',lambda a:'url('+url('static/katex/'+a[1],'font/woff2')+') format("woff2")',css)
    return '<style>'+css+'</style>'
def script(m):
    name=m[1]
    js=read(name)
    if name=='demo/samples.js':
        js=re.sub(r'"src": "([^"]+\.png)"',lambda a:'"src": "'+url(a[1],'image/png')+'"',js)
    return '<script>'+js.replace('</script','<\\/script')+'</script>'
html=read('index.html').replace('demo/favicon.ico',url('demo/favicon.ico','image/x-icon'))
html=re.sub(r'<link rel="stylesheet" href="([^"]+)">',stylesheet,html)
html=re.sub(r'<script defer src="([^"]+)"></script>','',html)
scripts='\n'.join(script(m) for m in re.finditer(r'<script defer src="([^"]+)"></script>',read('index.html')))
html=html.replace('</body>',scripts+'\n</body>')
html=html.replace('</head>','<!-- KaTeX\n'+read('static/katex/LICENSE')+' -->\n</head>')
Path(sys.argv[1]).write_text(html,encoding='utf-8')
