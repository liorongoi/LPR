"""Explicit private IPv4 HTTP profile. All admitted clients share one workspace."""
import ipaddress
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


def protect(app,address,networks,port):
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
        return app(local,start)
    return gateway


def main():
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
        server.restore()
        server.queue_log('starting private HTTP service')
        server.ensure_engine()
        host=f'{address}:{server.PORT}'
        print('Shared HTTP workspace http://'+host,flush=True)
        serve(protect(server.application,address,nets,server.PORT),listen=host,
              threads=6,connection_limit=64,max_request_body_size=server.MAX_BYTES+1,channel_timeout=180)


if __name__=='__main__':
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc))
