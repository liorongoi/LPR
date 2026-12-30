"""Offline, local-only TCP bind checks. stdout contains only the selected port."""
import argparse
import ipaddress
import json
import socket
import sys
from pathlib import Path


def available(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            # Match Waitress on rapid restart. listen() still rejects an active listener.
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((host, port))
            probe.listen(1)
            return True
        except OSError:
            return False


def choose(host, requested, interactive=False, shared=False):
    default = 443 if shared else 8765
    start = 8443 if shared else 8766
    options = []
    for port in [default, *range(start, start+256)]:
        if available(host, port):
            options.append(port)
        if len(options)==5:
            break
    if options:
        print(f'Free TCP ports on {host}: '+', '.join(map(str,options)),file=sys.stderr)
    fallback = options[0] if options else None
    while True:
        value = requested
        if interactive:
            prompt = f'Port number [Enter for {fallback}]: ' if fallback else 'Enter a port number: '
            print(prompt, file=sys.stderr, end='', flush=True)
            line = sys.stdin.readline()
            if not line:
                raise SystemExit('Port selection cancelled.')
            value = line.strip() or str(fallback)
        elif value == 'auto':
            value = str(fallback)
        elif not value:
            value = str(default)
        if value.isascii() and value.isdigit() and len(value)<=5:
            number=int(value)
            if (1024<=number<=65535 or (shared and number==443)) and available(host,number):
                return number
        message='Port unavailable or invalid. Choose a free TCP port from 1024 to 65535'+(' or 443' if shared else '')+'.'
        if not interactive:
            raise SystemExit(message)
        print(message,file=sys.stderr)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',default='')
    parser.add_argument('--prompt',action='store_true')
    parser.add_argument('--site',type=Path)
    args=parser.parse_args()
    host='127.0.0.1'
    if args.site:
        address=ipaddress.IPv4Address(json.loads(args.site.read_text())['ip'])
        if not address.is_private or address.is_unspecified:
            raise SystemExit('Provide a specific private IP in directory.json.')
        host=str(address)
    print(choose(host,args.port,args.prompt,bool(args.site)))
