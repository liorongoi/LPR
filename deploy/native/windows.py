from stage import *
import hashlib
w=root/'win'
shutil.copy('deploy/native/winport.py',w)
f=w/'user_windows.py'
shutil.copy('deploy/user_windows.py',f)
edit(f,"/ 'Platewise'","/ 'PlatewiseGPU'")
edit(f,'PlatewiseUserApp','PlatewiseGPUApp')
edit(f,'PORT = 8765',"""import winport
if sys.argv[1:]==['--choose']:
    try:
        winport.pick()
    except Exception as exc:
        DATA.mkdir(parents=True,exist_ok=True)
        (DATA/'setup-check.log').write_text(traceback.format_exc(),encoding='utf8')
        ctypes.windll.user32.MessageBoxW(None,str(exc),'Platewise Windows setup',0x10010)
        raise SystemExit(1)
    raise SystemExit(0)
HOST,PORT,GPU,NETWORKS=winport.load()
os.environ.update(PLATEWISE_LOCAL_PORT=str(PORT), PW_ADDRESS=HOST, PW_GPU_DEVICE=str(GPU), PW_CLIENTS=','.join(NETWORKS))""")
edit(f,"('127.0.0.1', PORT)","(HOST, PORT)")
edit(f,'Local port 8765','Chosen port')
edit(f,'loopback port 8765',"loopback port '+str(PORT)+' and GPU '+str(GPU)+'")
f=w/'open_local.py'
shutil.copy('deploy/open_local.py',f)
edit(f,'import time','import os\nurl="http://"+os.environ["PW_ADDRESS"]+":"+os.environ["PLATEWISE_LOCAL_PORT"]\nimport time')
edit(f,"'http://127.0.0.1:8765/","url+'/")
f=w/'server.py'
shutil.copy(ctx/'server.py',f)
edit(f,"sys.platform=='linux' and not ORIGIN","not ORIGIN")
edit(f,"    print(f'Platewise http://127.0.0.1:{PORT}',flush=True)", """    address=os.environ['PW_ADDRESS']
    print(f'Platewise http://{address}:{PORT}',flush=True)""")
edit(f,'ip=ipaddress.ip_address("127.0.0.1")',"""ip=ipaddress.ip_address(address)
    networks=[ipaddress.IPv4Network(n) for n in os.environ['PW_CLIENTS'].split(',') if n]""")
edit(f,"protect(application,ip,[],PORT,profile_key(DATA)),listen=f'127.0.0.1:", "protect(application,ip,networks,PORT,profile_key(DATA)),listen=f'{address}:")
f=w/'accelerator.py'
shutil.copy('deploy/native/accelerator.py',f)
edit(f,'name=ctypes.create_string_buffer(256)',"device=int(os.environ['PW_GPU_DEVICE'])\nname=ctypes.create_string_buffer(256)")
edit(f,'cuDeviceGetName(name,256,0)','cuDeviceGetName(name,256,device)')
edit(f,'NVIDIA device 0 unavailable','Selected NVIDIA device unavailable')
edit(f,"'CUDA device 0:'","'CUDA device',device")
edit(f,"'device_id':0","'device_id':device")
f=root/'installer.nsi'
edit(f,'Install Platewise offline for your Windows account.', 'Install for this PC or share with trusted clients. Review your GPU, address and port before installation.')
edit(f,'port 8765','chosen port')
edit(f,'  DetailPrint "Verifying libraries', '''  DetailPrint "Detecting NVIDIA devices and free local ports..."
  nsExec::ExecToLog '"$INSTDIR\\.venv\\python.exe" -X utf8 -B "$INSTDIR\\user_windows.py" --choose'
  Pop $0
  StrCmp $0 "0" picked
  StrCpy $1 "Setup cancelled or GPU detection failed. Existing installation unchanged."
  Goto rollback
picked:
  DetailPrint "Verifying libraries''')
with (root/'remove.nsh').open('a') as f:
    for n in ['listener.json','winport.py']:f.write('Delete "$INSTDIR\\'+n+'"\n')
with (w/'files.sha256').open('w') as out:
    for p in sorted(w.rglob('*')):
        if p.is_file() and p.name!='files.sha256':
            with p.open('rb') as s:out.write(hashlib.file_digest(s,'sha256').hexdigest()+'  '+str(p.relative_to(w))+'\n')
