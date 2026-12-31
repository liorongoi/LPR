"""Interactive offline configuration for the native Linux service."""
import ipaddress
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from native_network import settings
from ports import available


def discover():
    def ip(*args):
        return subprocess.check_output(['ip', '-o', '-4', *args], text=True).splitlines()

    routes = ip('route', 'show', 'default')
    primary = routes[0].split() if routes else []
    def field(name):
        return primary[primary.index(name)+1] if name in primary else ''

    rows = []
    for line in ip('addr', 'show', 'up'):
        parts = line.split()
        if len(parts)<4 or parts[2]!='inet' or 'tentative' in parts or 'dadfailed' in parts:
            continue
        iface = ipaddress.IPv4Interface(parts[3])
        if iface.ip.is_loopback or iface.ip.is_unspecified or iface.ip.is_multicast:
            continue
        dev = parts[1].split('@')[0]
        rank = (str(iface.ip)!=field('src'), dev!=field('dev'),
                dev.startswith(('docker','veth','br-','virbr','cni')), 'secondary' in parts)
        rows.append((rank, dev, iface))
    if not rows:
        raise ValueError('No active server IPv4 address. Check ip -br -4 address.')
    return [(dev, iface) for _,dev,iface in sorted(rows,key=lambda x:x[0])]


def ask(prompt):
    value = input(prompt).strip()
    if value.lower() in ('q','quit','cancel'):
        raise SystemExit('Cancelled. Saved configuration unchanged.')
    return value


def review(address='', clients=''):
    rows = discover()
    def lookup(value):
        for i, row in enumerate(rows,1):
            if value in (str(i),str(row[1].ip)):
                return row
        raise ValueError('Choose a listed address or number.')
    dev, iface = lookup(address) if address else rows[0]
    port = None
    while True:
        host = str(iface.ip)
        clients = clients or str(iface.network)
        try:
            settings(host,clients)
        except ValueError as err:
            print('Invalid client range.', err)
            clients = ask('Enter client IPs or CIDRs, comma-separated, or Enter for subnet: ')
            continue
        free = []
        for candidate in range(8765, 9022):
            if available(host,candidate):
                free.append(candidate)
                if len(free)==5:
                    break
        if port is not None and not available(host,port):
            print('That port is now busy. Review the new selection.')
            port = None
        if port is None and free:
            port = free[0]
        if port and port not in free:
            free = [port]+free[:4]
        print('\nPlatewise Linux 2.3.2 | Review before starting')
        print('Server IP       ',host,'on',dev)
        print('Allowed clients ',clients)
        print('Free TCP ports  ', ', '.join(map(str,free)) or 'Choose a custom port')
        if port:
            print('Selected port   ',port)
            print('Chrome URL      ',f'http://{host}:{port}')
        print('Data folder     ',os.environ.get('PLATEWISE_DATA',''))
        print('Password-free HTTP. Only approve trusted networks. Traffic is unencrypted.')
        if iface.network.prefixlen==32:
            print('This interface has a /32 mask. Check that client addresses are included.')
        action=ask('[A]pprove and start / [I]P / [C]lients / [P]ort / [Q]uit: ').lower()
        if action in ('a','approve','yes','y'):
            if (dev,iface) not in discover():
                raise ValueError('Server address or subnet changed. Run setup again.')
            if port and available(host,port):
                return host,clients,port
            print('Select an available port first.')
        elif action in ('i','ip'):
            for i,(name,addr) in enumerate(rows,1):
                print(f'{i}. {addr} on {name}')
            choice=ask('Server IP or number (Enter keeps current): ')
            if choice:
                try:
                    selected=lookup(choice)
                except ValueError as e:
                    print(e)
                    continue
                if selected!=(dev,iface):
                    dev,iface=selected
                    clients,port='',None
                    print('Updated client subnet and port for the selected address.')
        elif action in ('c','clients'):
            value=ask('Client IPs or CIDRs separated by commas (Enter keeps current): ')
            if value:
                try:
                    settings(host,value)
                    clients=value
                except ValueError as e:
                    print('Invalid clients. Keeping previous selection.',e)
        elif action in ('p','port'):
            value=ask('TCP port 1024-65535 (Enter keeps current): ')
            if value:
                if value.isascii() and value.isdigit() and len(value)<=5 and 1024<=int(value)<=65535 and available(host,int(value)):
                    port=int(value)
                else:
                    print('Invalid or busy port. Keeping previous selection.')
        else:
            print('Type A to approve, I, C or P to edit, or Q to cancel.')


if __name__=='__main__':
    try:
        chosen = review(*sys.argv[1:])
        with tempfile.NamedTemporaryFile(mode='w',dir='.',delete=False) as f:
            f.write('%s\n%s\n%s\n'%chosen)
        os.replace(f.name,Path('listener'))
    except (EOFError,KeyboardInterrupt):
        sys.exit('Setup cancelled.')
    except (OSError,ValueError,subprocess.CalledProcessError) as error:
        sys.exit(str(error))
