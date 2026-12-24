import asyncio
import base64
import collections
import datetime
import io
import ipaddress
import math
import secrets
import socket
import ssl
import tempfile
import time
import traceback
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import qrcode
from aiohttp import web
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from recognize import Engine, ROOT

STATIC = ROOT/'static'
LOCAL = '127.0.0.1'
LIMIT = 4*1024*1024
PHONE = ('mobile.js','mobile.css','jsQR.js')
DESKTOP = ('demo.png','multi.png')
json = web.json_response


def lan_ips():
    addresses = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            # Route lookup only, no datagram is sent.
            s.connect(('192.0.2.1', 9))
            addresses.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        addresses.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    return list(dict.fromkeys(a for a in addresses if private(a)))


def private(a):
    return any(ipaddress.ip_address(a) in ipaddress.ip_network(net)
               for net in ('192.168.0.0/16', '10.0.0.0/8', '172.16.0.0/12'))


def tls(ip):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'MathLink')])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now-datetime.timedelta(hours=1))
            .not_valid_after(now+datetime.timedelta(days=3))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]), False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
            .sign(key, hashes.SHA256()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'key.pem'
        path.write_bytes(cert.public_bytes(serialization.Encoding.PEM) + key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        ctx.load_cert_chain(path)
    return ctx, cert.fingerprint(hashes.SHA256()).hex()


def equals(x,y):
    return bool(x and y and x.isascii() and secrets.compare_digest(x, y))


def token():
    return secrets.token_hex(24)


def get_qr(url):
    buf = io.BytesIO()
    qrcode.make(url, box_size=6, border=4).save(buf, format='PNG')
    return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()


class Session:
    def __init__(self, ip, port, pin):
        self.host = f'{ip}:{port}'
        self.pin = pin
        self.admin = token()
        self.bridge = token()
        self.history = collections.deque(maxlen=12)
        self.serial = 0
        self.version = 0
        self.busy = 0
        self.engine = None
        self.model = 'loading'
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.renew()

    def renew(self):
        self.ticket = token()
        self.url = 'https://'+self.host+'/#'+self.pin+'.'+self.ticket
        self.qr = get_qr(self.url)
        self.code = f'{secrets.randbelow(1000000):06d}'
        self.expires = time.monotonic()+120
        self.tries = 5
        self.device = None
        self.device_expiry = 0
        self.version += 1

    @property
    def left(self):
        return max(0, math.ceil(self.expires-time.monotonic())) if self.tries and not self.device else 0

    async def prepare(self):
        try:
            self.engine = await asyncio.get_running_loop().run_in_executor(self.worker, Engine)
            self.model = 'ready'
        except Exception:
            traceback.print_exc()
            self.model = 'error'
        self.version += 1

    async def pair(self, req):
        if not self.left or not equals(req.headers.get('X-Ticket'), self.ticket):
            raise web.HTTPForbidden(text='二维码已失效，请在电脑上刷新')
        if not equals(req.headers.get('X-Code'), self.code):
            self.tries -= 1
            self.version += 1
            raise web.HTTPForbidden(text=f'配对码错误，还可尝试 {self.tries} 次')
        self.device = token()
        self.device_expiry = time.monotonic()+8*3600
        self.version += 1
        return json({'key':self.device})

    def auth_phone(self, req):
        if not equals(req.headers.get('X-Key'),self.device) or time.monotonic() >= self.device_expiry:
            raise web.HTTPUnauthorized(text='连接已失效，请重新扫码配对')

    async def photo(self, req, phone=True):
        if phone:
            self.auth_phone(req)
        if not self.engine:
            raise web.HTTPServiceUnavailable(text='电脑模型尚未就绪，请稍后再试')
        if self.busy >= 4:
            raise web.HTTPTooManyRequests(text='识别队列已满，请稍后重试')
        if req.content_length is None or not 0 < req.content_length <= LIMIT:
            raise web.HTTPBadRequest(text='图片为空或大于 4 MB')
        self.busy += 1
        self.version += 1
        try:
            async with asyncio.timeout(12):
                data = await req.read()
            if phone:
                self.auth_phone(req)
            self.serial += 1
            sid = self.serial
            mime = 'image/jpeg' if data[:2] == b'\xff\xd8' else 'image/png'
            if mime == 'image/png' and not data.startswith(b'\x89PNG\r\n\x1a\n'):
                raise web.HTTPBadRequest(text='请选择 JPEG 或 PNG')
            entry = dict(id=sid, parts=[], ms=0, warning='', source='手机' if phone else '电脑',
                         status='pending', photo='data:'+mime+';base64,'+base64.b64encode(data).decode())
            self.history.appendleft(entry)
            self.version += 1
            try:
                loop=asyncio.get_running_loop()
                def update(parts):
                    if entry['status']=='pending':
                        entry['parts']=parts
                        self.version+=1
                result = await loop.run_in_executor(
                    self.worker, self.engine.run, data, req.headers.get('X-Mode')!='one',
                    lambda parts:loop.call_soon_threadsafe(update,parts))
                entry.update(result,status='ready')
            except Exception as exc:
                msg = str(exc) if isinstance(exc, ValueError) and str(exc).startswith(('画面','图片尺寸','未找到','没有识别')) else '无法辨认，请对焦后只拍一条公式'
                entry.update(status='error',warning=msg)
                raise web.HTTPUnprocessableEntity(text=msg)
            if phone:
                self.auth_phone(req)
            return json(dict(id=sid,**result))
        finally:
            self.busy -= 1
            self.version += 1

    async def admin_api(self, req):
        if not equals(req.headers.get('X-Admin'), self.admin):
            raise web.HTTPUnauthorized()
        what = req.match_info['what']
        if what == 'renew':
            self.renew()
        elif what == 'clear':
            self.history.clear()
            self.version += 1
        elif what == 'bridge':
            return json({'key':self.bridge})
        elif what == 'image':
            return await self.photo(req,False)
        elif what == 'view':
            item = next((x for x in self.history if str(x['id'])==req.query.get('id')), None)
            if not item:
                raise web.HTTPNotFound()
            return json(item)
        elif what != 'state':
            raise web.HTTPNotFound()
        if self.device and time.monotonic() >= self.device_expiry:
            self.renew()
        body = dict(left=self.left, version=self.version, busy=self.busy, paired=bool(self.device),
                    model=self.model, address=self.host, tries=self.tries)
        if req.query.get('v') != str(self.version):
            body.update(qr=self.qr if self.left else '', pin=self.pin, code=self.code if self.left else '',
                        items=[{k:v for k,v in item.items() if k!='photo'} for item in self.history])
        return json(body)

    async def plugin(self, req):
        headers = {'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'X-Bridge, X-After',
                   'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Private-Network':'true'}
        if req.method == 'OPTIONS':
            return web.Response(headers=headers)
        if req.method != 'POST' or not equals(req.headers.get('X-Bridge'), self.bridge):
            raise web.HTTPUnauthorized()
        after = req.headers.get('X-After','')
        items = []
        if after.isdigit() and len(after)<14:
            for obj in reversed(self.history):
                if obj['id'] > int(after) and obj['status'] == 'ready' and obj['source']=='手机':
                    items.append(dict(id=obj['id'],parts=obj['parts'],warning=obj['warning']))
        return json({'serial':self.serial,'items':items},headers=headers)


def application(state, mobile, host):
    @web.middleware
    async def security(req, handler):
        if req.host != host or req.headers.get('Content-Encoding'):
            raise web.HTTPForbidden()
        res = await handler(req)
        res.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
                            'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
                            'Content-Security-Policy':"default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"})
        return res

    async def assets(req):
        name = req.match_info.get('asset') or ('mobile.html' if mobile else 'desktop.html')
        return web.FileResponse(STATIC/name)

    app = web.Application(middlewares=[security],client_max_size=LIMIT+1,
                          handler_args={'auto_decompress':False,'keepalive_timeout':20})
    app.router.add_get('/',assets)
    for path in PHONE if mobile else DESKTOP:
        app.router.add_get('/{asset:'+path.replace('.',r'\.')+'}',assets)
    if mobile:
        app.router.add_post('/pair',state.pair)
        app.router.add_post('/photo',state.photo)
    else:
        app.router.add_static('/katex',STATIC/'katex')
        app.router.add_post('/api/{what}',state.admin_api)
        app.router.add_route('*','/bridge',state.plugin)
    return app
