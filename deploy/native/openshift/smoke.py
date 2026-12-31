from pathlib import Path
import onnxruntime as ort
assert Path("/app/VERSION").read_text().strip()=="2.3.2" and "CUDAExecutionProvider" not in ort.get_available_providers()
import subprocess,sys,time,os,http.client,json
host=os.environ['PW_ROUTE']
def req(port,path='/',cookie='',data=None,status=200):
 c=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
 c.request('POST' if data else 'GET',path,data,{'Host':host,'Cookie':cookie,'Origin':'https://'+host})
 r=c.getresponse()
 b=r.read()
 assert r.status==status,(r.status,path,b[:120])
 return b,(r.getheader('Set-Cookie') or '').split(';')[0]
for p in (8777,8778):
 subprocess.Popen([sys.executable,'cluster.py','web'],env=dict(os.environ,PLATEWISE_LOCAL_PORT=str(p)))
 for i in range(90):
  try:
   c=http.client.HTTPConnection('127.0.0.1',p)
   c.request('GET','/health')
   assert c.getresponse().status==200
   break
  except OSError:time.sleep(.5)
 else:raise RuntimeError('no health')
a=req(8777)[1]; b=req(8778)[1]
assert a and a!=b
j=json.loads(req(8777,'/api/jobs?name=sample.jpg',a,open('static/car.jpg','rb').read())[0])['id']
assert j.encode() in req(8778,'/api/jobs',a)[0]
assert j.encode() not in req(8778,'/api/jobs',b)[0]
req(8778,'/api/jobs/'+j,b,status=404)
req(8778,'/api/jobs/'+j+'/delete?revision=1',b,b'{}',404)
subprocess.Popen([sys.executable,'cluster.py','worker'])
for i in range(90):
 data=req(8778,'/api/jobs',a)[0]
 if b'"review"' in data:break
 time.sleep(1)
else:raise RuntimeError(data[:400])
print('Cross-replica owner access, isolation, deletion denial, health and worker processing passed')
