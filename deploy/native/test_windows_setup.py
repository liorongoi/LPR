import sys,ctypes as c,struct,socket,json,tempfile
from pathlib import Path
from unittest.mock import patch
# Run as a script against either the source tree or the extracted installer.
if __name__ != '__main__':
    import unittest
    raise unittest.SkipTest('Run directly with an optional extracted Windows payload directory.')
folder = Path(__file__).resolve().parent
sys.path[:0] = [str(Path(sys.argv[1]).resolve()) if len(sys.argv)>1 else str(folder),str(folder.parent/'linux-http')]
import winport as w
import http_server as http
import ipaddress
def row(a,idx,mask,flags=1):
    return struct.pack('<4sI4s10xH',socket.inet_aton(a),idx,socket.inet_aton(mask),flags)
raw=struct.pack('<I',4)+row('127.0.0.1',1,'255.0.0.0')+row('10.0.0.15',2,'255.255.0.0')+row('13.25.33.60',3,'255.255.255.0')+row('10.0.8.55',4,'255.255.255.0',8)
addrs=w.parse_table(raw,3)
assert addrs==[('127.0.0.1',''),('13.25.33.60','13.25.33.0/24'),('10.0.0.15','10.0.0.0/16')],addrs
def check_layout():
    buf=w.dialog_template()
    header=struct.unpack_from('<IIHhhhhHH',buf)
    pos=22
    def string():
        nonlocal pos
        while buf[pos:pos+2]!=b'\x00\x00':
            assert pos<len(buf)
            pos+=2
        pos+=2
    string()
    pos+=2
    string()
    ids=[]
    for _ in range(header[2]):
        pos=(pos+3)&~3
        _,_,x,y,width,height,idx,sentinel,kind=struct.unpack_from('<IIhhhhHHH',buf,pos)
        assert sentinel==65535 and kind in [128,129,130,133]
        assert x+width<=header[5] and y+height<=header[6]
        pos+=22
        ids.append(idx)
        string()
        assert buf[pos:pos+2]==bytes(2)
        pos+=2
    assert pos==len(buf) and len(set(ids))==len(ids)
check_layout()
class Fn:
    def __init__(self,f):self.f=f
    def __call__(self,*a):return self.f(*a)
class UI:
    def __init__(self,mode):
        self.mode=mode
        self.groups={}
        self.value={}
        self.selected={}
        self.result=None
        self.warnings=0
    def __getattr__(self,key):
        return Fn(getattr(self,'do_'+key,None) if hasattr(type(self),'do_'+key) else lambda *a:1)
    def do_SendDlgItemMessageW(self,h,item,msg,wp,lp):
        if msg==0x14b:self.groups[item]=[]
        if msg==0x143:self.groups[item].append(lp.value)
        if msg==0x14e:
            self.selected[item]=wp
            self.value[item]=self.groups[item][wp]
        if msg==0x147:return self.selected[item]
        return 1
    def do_SetDlgItemTextW(self,h,i,v):self.value[i]=v
    def do_GetDlgItemTextW(self,h,i,buf,n):buf.value=self.value[i]
    def do_EndDialog(self,h,res):self.result=res
    def do_MessageBoxW(self,*a):self.warnings+=1
    def do_DialogBoxIndirectParamW(self,inst,template,parent,cb,param):
        cb(1,0x110,0,0)
        assert self.value[13]=='This PC only' and self.value[14]=='Local computer only'
        assert '127.0.0.1' in self.value[12] and len(self.groups[11])==5
        if self.mode=='cancel':cb(1,0x10,0,0);return self.result
        if self.mode!='local':
            self.selected[13]=1
            cb(1,0x111,65536+13,0)
            assert self.value[14]=='13.25.33.0/24'
            assert '13.25.33.60' in self.value[12]
            self.selected[10]=1
            self.value[11]='8765'
            cb(1,0x111,1,0)
            assert self.result is None and self.warnings==1
            self.value[11]='9123'
            cb(1,0x111,5*65536+11,0)
            assert self.value[12].endswith(':9123')
            if self.mode=='change':
                self.value[14]='invalid'
                cb(1,0x111,1,0)
                assert self.warnings==2 and self.result is None
                self.value[14]='13.25.33.55,10.1.0.0/16'
        cb(1,0x111,1,0)
        return self.result
for mode in ['local','cancel','shared','change']:
    ui=UI(mode)
    with patch.object(c,'WinDLL',return_value=ui,create=True),patch.object(c,'WINFUNCTYPE',return_value=lambda x:x,create=True),patch.object(w,'interfaces',return_value=addrs),patch.object(w,'available',side_effect=lambda port,h:port!=8765):
        result=w.review(['RTX A4000','RTX A6000'],None,0)
    if mode=='local':assert result==['127.0.0.1',8766,0,[]]
    if mode=='cancel':assert result is None;continue
    if mode=='shared':assert result==['13.25.33.60',9123,1,['13.25.33.0/24']]
    if mode=='change':assert result[-1]==['13.25.33.55/32','10.1.0.0/16']
    with tempfile.TemporaryDirectory() as tmp,patch.object(w,'config',Path(tmp)/'listener.json'):
        w.config.write_text(json.dumps(result))
        host,port,gpu,networks=w.load()
        handler=http.protect(lambda e,s:[b'OK'],ipaddress.ip_address(host),list(map(ipaddress.ip_network,networks)),port,b'x'*32)
        for peer,allowed in [(host,True),('13.25.33.55',mode!='local'),('13.25.33.54',mode=='shared'),('10.1.0.12',mode=='change'),('10.4.1.3',False)]:
            env=dict(REMOTE_ADDR=peer,HTTP_HOST=f'{host}:{port}',PATH_INFO='/health',REQUEST_METHOD='GET')
            assert (handler(env,lambda *a:None)==[b'OK'])==allowed
print('Simulated local, cancelled, shared, custom settings, IP table, dialog structure and client filters passed')
