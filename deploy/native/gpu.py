from stage import *
import sys,hashlib,tarfile
if sys.argv[1:] not in (["win"],["linux"]):
    raise SystemExit("Choose win or linux.")
win=sys.argv[1]=='win'
target=root/sys.argv[1]
osname='x86_64-pc-windows-msvc' if win else 'x86_64-manylinux_2_28'
if win:
    shutil.copytree('.bench/windows-user',target,ignore=shutil.ignore_patterns('onnxruntime','onnxruntime-*.dist-info','files.sha256','__pycache__'))
    site=target/'.venv/Lib/site-packages'
else:
    with tarfile.open('.bench/kit-user/runtime.tar.gz') as t:
        t.extractall(target,members=[f for f in t if '/site-packages/onnxruntime' not in f.name],filter='data')
    site=target/'.venv/lib/python3.12/site-packages'
for p in [root/osname,root/('more-'+osname)]:
    assert (p/'nvidia').is_dir()
    shutil.copytree(p,site,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
for name in ['http_server.py','server.py','app.js','index.html','style.css']:
    shutil.copy(ctx/name,target/('static' if '.'+name.split('.')[-1]!='.py' else '.'))
for name in ['vision.py','regional.py','scripts_ocr.py']:
    f=target/name
    lines=[]
    for line in Path(name).read_text().splitlines():
        line=line.replace("providers=['CPUExecutionProvider']","providers=accelerator.providers").replace('providers=["CPUExecutionProvider"]','providers=accelerator.providers')
        if 'ort.InferenceSession(' in line: line=line.replace('ort.InferenceSession(','accelerator.checked(ort.InferenceSession(')+')'
        if 'return create_detector(' in line: line=line.replace('return create_detector(','return accelerator.checked(create_detector(')
        if line.strip()=='sess_options=opts)': line+=')'
        lines.append(line)
    f.write_text('import accelerator\n'+'\n'.join(lines)+'\n')
    compile(f.read_text(),str(f),'exec')
shutil.copy('deploy/native/accelerator.py',target)
shutil.copy('deploy/offline_check.py',target)
if win:
    edit(target/'user_windows.py',"/ 'Platewise'","/ 'PlatewiseGPU'")
    files=sorted(p for p in target.rglob('*') if p.is_file())
    def digest(f):
        with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
    (target/'files.sha256').write_text(''.join(digest(p)+'  '+str(p.relative_to(target))+'\n' for p in files))
    dirs=sorted((p for p in target.rglob('*') if p.is_dir()),key=lambda p:-len(p.parts))
    def line(p):
        return ('RMDir' if p.is_dir() else 'Delete')+' "$INSTDIR\\'+str(p.relative_to(target)).replace('/','\\').replace('$','$$')+'"\n'
    (root/'remove.nsh').write_text(''.join(map(line,files+[target/'files.sha256']+dirs)))
    shutil.copy('deploy/version.nsh',root)
    edit(root/'version.nsh','OutFile "../','OutFile "')
    shutil.copy(ctx/'VERSION',root)
    f=root/'installer.nsi'
    shutil.copy('deploy/windows_user.nsi',f)
    for a,b in [('../.bench/windows-user/*','win/*'),('../.bench/user-remove.nsh','remove.nsh'),('PlatewiseUser','PlatewiseGPU'),('Platewise User','Platewise GPU'),('Platewise Check','Platewise GPU Check'),('Platewise-User-Setup','Platewise-RTX'),('1073741824','5368709120'),('1 GiB','5 GiB'),('User Edition','GPU Edition'),('Platewise\\setup-check','PlatewiseGPU\\setup-check')]: edit(f,a,b) if a in f.read_text() else None
else:
    for name in ['setup_network.py','native_network.py']:
        shutil.copy(Path('deploy/native')/name,target)
    f=target/'http_server.py'
    s=f.read_text()
    f.write_text(s[:s.index('PRIVATE=')]+'from native_network import settings\n\n\n'+s[s.index('def profile_key'):])
    for cmd in ('check','install','start','status','stop','uninstall'):
        shutil.copy('deploy/native/control.sh',target/(cmd+'.sh'))
    (target/'.pw230-native').touch()
    shutil.copy('deploy/native/LINUX.md',target/'START-HERE.md')
    with (target/'SHA256SUMS').open('w') as out:
        for p in sorted(target.rglob('*')):
            if p.is_file() and p != target/'SHA256SUMS':
                with p.open('rb') as stream:
                    out.write(hashlib.file_digest(stream,'sha256').hexdigest()+'  ./'+str(p.relative_to(target))+'\n')
