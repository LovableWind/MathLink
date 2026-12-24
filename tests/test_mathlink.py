import unittest
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from aiohttp.test_utils import TestServer, TestClient
from app import application, Session, LOCAL, STATIC
from recognize import Engine


class Protocol(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.state=Session(LOCAL,8473,'0'*64)
        self.state.code='001234'
        self.auth={'X-Ticket':self.state.ticket,'X-Code':self.state.code}
        self.phone=TestClient(TestServer(application(self.state,True,self.state.host)))
        self.pc=TestClient(TestServer(application(self.state,False,'127.0.0.1:8472')))
        await self.phone.start_server()
        await self.pc.start_server()

    async def asyncTearDown(self):
        await self.phone.close()
        await self.pc.close()
        self.state.worker.shutdown()

    async def post(self,path,headers=None,data=None,pc=False):
        headers={'Host':('127.0.0.1:8472' if pc else self.state.host),**(headers or {})}
        return await (self.pc if pc else self.phone).post(path,headers=headers,data=data)

    async def test_pair_once(self):
        r=await self.post('/pair',self.auth)
        self.assertEqual(r.status,200)
        key=(await r.json())['key']
        self.assertEqual((await self.post('/pair',self.auth)).status,403)
        self.assertEqual((await self.post('/photo',{'X-Key':key})).status,503)
        self.state.renew()
        self.assertEqual((await self.post('/photo',{'X-Key':key})).status,401)

    async def test_expiry(self):
        self.state.expires=time.monotonic()-1
        self.assertEqual((await self.post('/pair',self.auth)).status,403)

    async def test_attempts(self):
        for _ in range(5):
            r=await self.post('/pair',{**self.auth,'X-Code':'000000'})
            self.assertEqual(r.status,403)
        self.assertEqual((await self.post('/pair',self.auth)).status,403)

    async def test_separation(self):
        self.assertEqual((await self.post('/api/state',{'X-Admin':self.state.admin})).status,404)
        self.assertEqual((await self.post('/api/state',pc=True)).status,401)
        self.assertEqual((await self.post('/photo')).status,401)
        self.assertEqual((await self.post('/bridge',pc=True)).status,401)
        self.assertEqual((await self.post('/bridge',{'X-Bridge':self.state.bridge},pc=True)).status,200)
        self.assertEqual((await self.post('/api/state',{'Host':'wrong','X-Admin':self.state.admin},pc=True)).status,403)

    async def test_bridge(self):
        class Dummy:
            def run(self,data,multi,progress):
                return dict(parts=[dict(tex='x',done=True,warning='')],ms=1,warning='')
        self.state.engine=Dummy()
        key=(await (await self.post('/pair',self.auth)).json())['key']
        self.assertEqual((await self.post('/photo',{'X-Key':key},b'bad')).status,400)
        r=await self.post('/photo',{'X-Key':key},(STATIC/'demo.png').read_bytes())
        self.assertEqual(r.status,200)
        data=await (await self.post('/bridge',{'X-Bridge':self.state.bridge,'X-After':'0'},pc=True)).json()
        self.assertEqual(data['items'][0]['parts'][0]['tex'],'x')
        self.assertNotIn('photo',data['items'][0])


class Recognition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def test_mixed_page(self):
        result = self.engine.run((STATIC.parent/'desktop'/'lesson.png').read_bytes())
        self.assertEqual([p['kind'] for p in result['parts']], ['inline','display','display'])
        self.assertIn(r'\int', result['parts'][-1]['tex'])

    def test_prose_only(self):
        result = self.engine.run((STATIC.parent/'demo'/'nofml.png').read_bytes())
        self.assertEqual(result['parts'], [])

    def test_local(self):
        engine=self.engine
        p=engine.run((STATIC/'multi.png').read_bytes())
        print('Multi:',p['ms'],'ms')
        self.assertEqual(len(p['parts']),3)
        for part,expected in zip(p['parts'],[r'\int','c^{2}','matrix']):
            self.assertIn(expected,part['tex'])
        r=engine.run((STATIC/'demo.png').read_bytes(),False)
        self.assertIn('x^{2}',r['parts'][0]['tex'])
        print('Single:',r['ms'],'ms')


if __name__=='__main__':
    unittest.main()
