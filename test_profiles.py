import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import server
sys.path.insert(0,str(Path(__file__).parent/'deploy/linux-http'))
from http_server import settings,protect,profile_key
sys.path.pop(0)


class ProfileTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for name,value in [('DATA',self.root),('JOBS',{}),('watched',[]),('engine',None),('cluster',None),('PORT',8765)]:
            ctx=patch.object(server,name,value)
            ctx.start()
            self.addCleanup(ctx.stop)
        self.host='192.168.1.2:8765'
        self.start()
        self.a=self.visit()
        self.b=self.visit()
        self.assertNotEqual(self.a,self.b)

    def start(self):
        self.app=protect(server.application,*settings('192.168.1.2','192.168.1.0/24'),8765,profile_key(self.root))

    def call(self,cookie,path,body=None,status=200):
        response=[]
        u=urlsplit(path)
        env=dict(HTTP_HOST=self.host,HTTP_COOKIE=cookie,PATH_INFO=u.path,QUERY_STRING=u.query,
                 REQUEST_METHOD='POST' if body is not None else 'GET',REMOTE_ADDR='192.168.1.3',
                 HTTP_ORIGIN='http://'+self.host,CONTENT_LENGTH=str(len(body or b'')))
        env['wsgi.input']=io.BytesIO(body or b'')
        data=b''.join(self.app(env,lambda s,h:response.extend([s,dict(h)])))
        self.assertEqual(response[0][:3],str(status),path)
        if u.path=='/':
            header=response[1]['Set-Cookie']
            self.assertIn('HttpOnly',header)
            self.assertIn('SameSite=Strict',header)
            return header.split(';')[0]
        return json.loads(data)

    def visit(self):
        return self.call('','/')

    def test_filter_and_block_foreign_jobs(self):
        key=self.call(self.a,'/api/jobs?name=first.jpg',b'abc')['id']
        self.assertEqual(self.call(self.b,'/api/jobs?detail='+key),[])
        self.assertEqual(self.call(self.a,'/api/jobs')[0]['id'],key)
        for path in ['/api/jobs/'+key+'/cards','/media/'+key+'/0-original.png','/report/'+key]:
            self.call(self.b,path,status=404)
        for op in ['delete','accept','approve','correct','exclude','place','decision','stop','pause','resume']:
            self.call(self.b,'/api/jobs/'+key+'/'+op,b'',404)
        self.assertIn(key,server.JOBS)

    def test_cookie_and_restore(self):
        key=self.call(self.a,'/api/jobs?name=only.jpg',b'x')['id']
        self.call('','/api/jobs',status=403)
        self.call(self.a+'a','/api/jobs',status=403)
        self.start()
        server.JOBS.clear()
        server.restore()
        self.assertEqual(self.call(self.a,'/'),self.a)
        self.assertEqual(self.call(self.a,'/api/jobs')[0]['id'],key)
        self.assertEqual(self.call(self.b,'/api/jobs'),[])
        server.JOBS[key].pop('profile')
        self.assertEqual(self.call(self.a,'/api/jobs'),[])

    def test_team_watchlist(self):
        self.call(self.a,'/api/watchlist',b'ABC1234')
        self.assertEqual(self.call(self.a,'/api/watchlist'),self.call(self.b,'/api/watchlist'))
