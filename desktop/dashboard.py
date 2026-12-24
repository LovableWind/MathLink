import asyncio
from pathlib import Path
import sys
import webbrowser
from aiohttp import web

import app
from app import LOCAL, Session, tls, equals
from .networks import choices

HERE=Path(__file__).absolute().parent
PORT=8473


async def listen(application,ip,port,ctx=None):
    runner=web.AppRunner(application,access_log=None,shutdown_timeout=2)
    await runner.setup()
    try:
        await web.TCPSite(runner,ip,port,ssl_context=ctx).start()
        return runner
    except BaseException:
        await runner.cleanup()
        raise


class Dashboard(Session):
    def __init__(self):
        super().__init__(LOCAL,PORT,'')
        self.mobile=None
        self.ip=LOCAL
        self.ports=[]
        self.lock=asyncio.Lock()
        self.error=''
        self.shutdown=asyncio.Event()

    async def switch(self,ip,allow_loopback=False):
        async with self.lock:
            if ip==self.ip and (self.mobile or not allow_loopback):
                return
            if self.busy:
                raise web.HTTPConflict(text='请等识别完成后再切换网络')
            new=None
            pin=''
            if ip!=LOCAL or allow_loopback:
                ctx,pin=tls(ip)
                try:
                    new=await listen(app.application(self,True,f'{ip}:{PORT}'),ip,PORT,ctx)
                except OSError as exc:
                    raise web.HTTPConflict(text='无法使用该网卡，请检查网络和端口 8473，或刷新后重试。') from exc
            old=self.mobile
            self.mobile=new
            self.ip=ip
            self.host=f'{ip}:{PORT}'
            self.pin=pin
            self.error=''
            self.renew()
            if old:
                await old.cleanup()

    async def admin_api(self,req):
        if not equals(req.headers.get('X-Admin'),self.admin):
            raise web.HTTPUnauthorized()
        what=req.match_info['what']
        if what in ('networks','switch'):
            ports=await asyncio.to_thread(choices)
            if what=='switch':
                ip=req.query.get('ip','')
                if ip not in [p['ip'] for p in ports]:
                    raise web.HTTPBadRequest(text='当前电脑上找不到此地址，请刷新网络列表。')
                await self.switch(ip)
            return web.json_response(dict(ports=ports,ip=self.ip,error=self.error,online=bool(self.mobile)))
        if what=='quit':
            asyncio.get_running_loop().call_later(.25,self.shutdown.set)
            return web.json_response({'ok':True})
        return await super().admin_api(req)


def desktop_app(state):
    # Override just the desktop assets. Mobile assets and KaTeX stay in the
    # existing installation so updating the GUI does not duplicate the models.
    @web.middleware
    async def ui(req,handler):
        if req.path in ('/','/desktop.js','/desktop.css','/lesson.png') and req.method in ('GET','HEAD'):
            return web.FileResponse(HERE/(req.path[1:] or 'desktop.html'))
        return await handler(req)
    a=app.application(state,False,f'{LOCAL}:8472')
    a.middlewares.append(ui)
    return a


async def serve():
    state=Dashboard()
    runner=await listen(desktop_app(state),LOCAL,8472)
    try:
        state.ports=await asyncio.to_thread(choices)
        test='--test-loopback' in sys.argv
        try:
            await state.switch(LOCAL if test else state.ports[0]['ip'],allow_loopback=test)
        except web.HTTPConflict as exc:
            state.error=exc.text
        url=f'http://{LOCAL}:8472/#'+state.admin
        print('Desktop (private):',url,flush=True)
        print('Phone endpoint:',state.host,flush=True)
        if '--no-browser' not in sys.argv:
            await asyncio.to_thread(webbrowser.open,url)
        await state.prepare()
        print('Model:',state.model,flush=True)
        await state.shutdown.wait()
    finally:
        state.renew()
        if state.mobile:
            await state.mobile.cleanup()
        await runner.cleanup()
        state.worker.shutdown(cancel_futures=True)
