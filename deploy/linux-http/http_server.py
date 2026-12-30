"""Explicit private IPv4 HTTP profile. Each browser profile owns its jobs."""
import hashlib
import hmac
from http.cookies import SimpleCookie, CookieError
import ipaddress
import json
from pathlib import Path
import re
import secrets
import os
import sys

PRIVATE=tuple(map(ipaddress.ip_network,['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']))


def settings(ip,clients):
    address=ipaddress.IPv4Address(ip)
    if not any(address in net for net in PRIVATE):
        raise ValueError('Use a private server IPv4 address.')
    networks=[ipaddress.IPv4Network(s.strip()) for s in clients.split(',')]
    if not all(any(n.subnet_of(net) for net in PRIVATE) for n in networks):
        raise ValueError('Allow only private IPv4 clients or subnets.')
    return address,networks


def profile_key(folder):
    path=folder/'profile.key'
    if not path.exists():
        with path.open('xb') as stream:
            stream.write(secrets.token_bytes(32))
            stream.flush()
            os.fsync(stream.fileno())
    key=path.read_bytes()
    if len(key)!=32:
        raise RuntimeError('Recover the profile key from the server backup.')
    return key


def signed(key, purpose, profile):
    message=f'platewise/{purpose}/{profile}'.encode('ascii')
    return hmac.digest(key,message,'sha256').hex()


def recovery_file(key,profile):
    if not isinstance(profile,str) or not re.fullmatch('[a-f0-9]{64}',profile):
        raise ValueError('This job has no private workspace.')
    return f'Platewise-1.{profile}.{signed(key,"recovery",profile)}'.encode('ascii')


def admin_recovery(root,job_id):
    if not re.fullmatch('[a-f0-9]{32}',job_id):
        raise ValueError('Expected a job ID.')
    job=json.loads((root/job_id/'state.json').read_bytes())
    if job.get('id')!=job_id:
        raise ValueError('Job ID mismatch.')
    key=(root/'profile.key').read_bytes()
    if len(key)!=32:
        raise ValueError('Invalid server key.')
    return recovery_file(key,job.get('profile'))


def protect(app,address,networks,port,key):
    cookie_name=f'platewise_{port}'

    def profile_cookie(env):
        jar=SimpleCookie()
        try:
            jar.load(env.get('HTTP_COOKIE',''))
        except CookieError:
            return None
        if cookie_name not in jar:
            return None
        value=jar[cookie_name].value
        match=re.fullmatch(r'p1[.]([a-f0-9]{64})[.]([a-f0-9]{64})',value)
        if match and hmac.compare_digest(signed(key,'session',match[1]),match[2]):
            return match[1]
        # Upgrade an existing 2.2.8 browser without changing the job owner.
        legacy=re.fullmatch(r'([a-f0-9]{64})[.]([a-f0-9]{64})',value)
        if legacy:
            token=legacy[1].encode('ascii')
            if hmac.compare_digest(hmac.digest(key,token,'sha256').hex(),legacy[2]):
                return hashlib.sha256(token).hexdigest()
        return None

    def cookie(profile):
        value=f'p1.{profile}.{signed(key,"session",profile)}'
        return ('Set-Cookie',f'{cookie_name}={value}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000')

    def recovery(env,start,profile):
        headers=[('Cache-Control','no-store'),('X-Content-Type-Options','nosniff')]
        if env['REQUEST_METHOD']!='POST' or env.get('HTTP_X_PLATEWISE')!='recovery':
            start('403 Forbidden',headers)
            return [b'']
        if env['PATH_INFO']=='/api/workspace/save':
            start('200 OK',headers+[('Content-Type','application/octet-stream'),
                ('Content-Disposition',f'attachment; filename="Platewise-{profile[:10]}.pwkey"')])
            return [recovery_file(key,profile)]
        headers.append(('Content-Type','application/json'))
        length=env.get('CONTENT_LENGTH','')
        raw=env['wsgi.input'].read(int(length)) if re.fullmatch('[0-9]{1,3}',length) else b''
        match=re.fullmatch(rb'Platewise-1[.]([a-f0-9]{64})[.][a-f0-9]{64}',raw)
        if not match or not hmac.compare_digest(raw,recovery_file(key,match[1].decode('ascii'))):
            start('400 Bad Request',headers)
            return [b'{"error":"Invalid recovery file or different Platewise server."}']
        start('200 OK',headers+[cookie(match[1].decode('ascii'))])
        return [b'{"ok":true}']

    authority=f'{address}:{port}'
    origin='http://'+authority
    def gateway(env,start):
        try:
            peer=ipaddress.IPv4Address(env['REMOTE_ADDR'])
        except (KeyError,ValueError):
            peer=None
        if (not peer or not (peer==address or any(peer in n for n in networks))
                or env.get('HTTP_HOST')!=authority
                or env.get('HTTP_ORIGIN',origin)!=origin
                or (env['REQUEST_METHOD']=='POST' and 'HTTP_ORIGIN' not in env)
                or env.get('HTTP_SEC_FETCH_SITE','none') not in ('none','same-origin')):
            start('403 Forbidden',[('Content-Type','text/plain'),('Cache-Control','no-store')])
            return [b'Client address, host or origin denied.']
        # Only validated requests enter the local application. Never trust forwarding headers.
        local=dict(env,HTTP_HOST=f'127.0.0.1:{port}')
        if 'HTTP_ORIGIN' in env:
            local['HTTP_ORIGIN']='http://'+local['HTTP_HOST']
        path=env['PATH_INFO']
        if path=='/health':
            return app(local,start)
        profile=profile_cookie(env)
        landing=env['REQUEST_METHOD']=='GET' and path in ('/','/static/index.html','/static/compare.html')
        if not profile:
            if not landing:
                start('403 Forbidden',[('Content-Type','application/json'),('Cache-Control','no-store')])
                return [b'{"error":"Allow cookies and reopen Platewise in your usual Chrome profile."}']
            profile=secrets.token_hex(32)
        # The bearer cookie stays out of jobs, audit entries, exports and application code.
        local.pop('HTTP_COOKIE',None)
        local['platewise.profile']=profile
        if path in ('/api/workspace/save','/api/workspace/restore'):
            return recovery(env,start,profile)
        if not landing:
            return app(local,start)
        def remember(status,headers,*args):
            return start(status,headers+[cookie(profile)],*args)
        return app(local,remember)
    return gateway


def main():
    if len(sys.argv)==3 and sys.argv[1]=='--recover':
        sys.stdout.buffer.write(admin_recovery(Path('/data/.jobs'),sys.argv[2]))
        return
    address,nets=settings(os.environ['PW_ADDRESS'],os.environ['PW_CLIENTS'])
    if sys.argv[1:]==['--choose']:
        from ports import choose
        print(choose(str(address),os.environ.get('PW_PORT',''),os.environ.get('PW_ASK')=='yes'))
        return
    import fcntl
    import server
    from waitress import serve
    if server.ORIGIN or server.ADMINS or server.DATA.parent.as_posix()!='/data':
        raise SystemExit('Invalid server profile')
    os.umask(0o077)
    server.DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (server.DATA/'service.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        key=profile_key(server.DATA)
        server.restore()
        server.queue_log('starting private HTTP service')
        server.ensure_engine()
        host=f'{address}:{server.PORT}'
        print('Platewise private jobs http://'+host,flush=True)
        serve(protect(server.application,address,nets,server.PORT,key),listen=host,
              threads=6,connection_limit=64,max_request_body_size=server.MAX_BYTES+1,channel_timeout=180)


if __name__=='__main__':
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc))
