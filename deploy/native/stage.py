from pathlib import Path
import shutil
import os
root=Path(os.environ.get('PW_BUILD_DIR','.bench/pw230'))
ctx=root/'ctx'
ctx.mkdir(parents=True, exist_ok=True)
def edit(file,a,b):
    t=file.read_text()
    assert a in t,a
    file.write_text(t.replace(a,b))
for f in ('server.py','cluster.py','static/app.js','static/index.html','static/style.css','deploy/linux-http/http_server.py'):
    shutil.copy(f,ctx)
f=ctx/'http_server.py'
edit(f,'port,key):','port,key,route=None):')
edit(f,'Max-Age=31536000\')','Max-Age=31536000\'+("; Secure" if route else ""))')
edit(f,"origin='http://'+authority","origin='https://'+route if route else 'http://'+authority\n    authority=route or authority")
edit(f,'if (not peer or not (peer==address or any(peer in n for n in networks))','''if route and env.get("REMOTE_ADDR")=="127.0.0.1" and env["PATH_INFO"]=="/health":
            return app(env,start)
        if ((not route and (not peer or not (peer==address or any(peer in n for n in networks))))''')
edit(f,"if server.ORIGIN or server.ADMINS or server.DATA.parent.as_posix()!='/data':","if server.ORIGIN or server.ADMINS or not os.environ.get('PLATEWISE_DATA'):")
edit(ctx/'server.py','if scoped:', 'if scoped and not cluster:')
edit(ctx/'server.py',"serve(application,listen=",'''from http_server import profile_key,protect
    import ipaddress
    ip=ipaddress.ip_address("127.0.0.1")
    serve(protect(application,ip,[],PORT,profile_key(DATA)),listen=''')
f=ctx/'cluster.py'
edit(f,'j = current(read(folder),watch())','''j = read(folder)
            if not handler.profile or j.get("profile")!=handler.profile:
                raise KeyError()
            j = current(j,watch())''')
edit(f,"if path.startswith('/report/'):","if path.startswith(('/report/','/media/','/api/jobs/')):")
a=f.read_text()
f.write_text(a[:a.index('        if not s.ORIGIN')]+'''        from http_server import protect,profile_key
        with lock(s.DATA/'profile.lock'):
            key=profile_key(s.DATA)
        service=protect(s.application,None,[],8765,key,os.environ['PW_ROUTE'])
        serve(service,listen='0.0.0.0:8765',threads=8,connection_limit=64,
              max_request_body_size=s.MAX_BYTES+1,channel_timeout=180)
'''+a[a.index('    else:\n        raise ValueError(\'Expected web'):])
for module in 'safety retention pipeline media decode_video watchlist report learning vision recovery restoration tracks plate_layout scripts_ocr regional regional_data optics intensive'.split():
    shutil.copy(module+'.py',ctx)
for name in 'compare.html compare.js workbooks.js training.js print.js car.jpg platewise.ico'.split():
    shutil.copy(Path('static')/name,ctx)
(ctx/'Dockerfile').write_text('''FROM platewise-offline:2.2.7-local
COPY *.py /app/
COPY *.js *.html *.css car.jpg platewise.ico /app/static/
COPY VERSION /app/VERSION
LABEL org.opencontainers.image.version="2.3.2"
HEALTHCHECK NONE
CMD ["python","cluster.py","web"]
''')
(ctx/'VERSION').write_text('2.3.2')
edit(ctx/'cluster.py','None,[],8765,key','None,[],s.PORT,key')
edit(ctx/'cluster.py',"listen='0.0.0.0:8765'","listen=f'0.0.0.0:{s.PORT}'")
edit(ctx/'http_server.py',"cookie_name=f'platewise_{port}'","cookie_name='__Host-platewise' if route else f'platewise_{port}'")
