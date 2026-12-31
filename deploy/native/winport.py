"""Offline Windows workstation configuration. Loopback unless sharing is approved."""
import ctypes as c
import ipaddress
import json
import os
from pathlib import Path
import socket
import struct

HOST = '127.0.0.1'
config = Path(__file__).with_name('listener.json')


def available(port, host=HOST):
    if not 1024 <= port <= 65535:
        return False
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            sock.bind((host, port))
            sock.listen(1)
        return True
    except OSError:
        return False


def choices(previous, host=HOST):
    result = []
    if type(previous) is int and available(previous, host):
        result.append(previous)
    for port in range(8765, 9022):
        if port not in result and available(port, host):
            result.append(port)
        if len(result) == 5:
            break
    return result


def devices():
    driver = c.WinDLL(str(Path(os.environ['SystemRoot'])/'System32/nvcuda.dll'))
    count = c.c_int()
    if driver.cuInit(0) or driver.cuDeviceGetCount(c.byref(count)) or not count.value:
        raise RuntimeError('No CUDA device available. Check the NVIDIA driver.')
    names = []
    for number in range(count.value):
        name = c.create_string_buffer(256)
        if driver.cuDeviceGetName(name, len(name), number):
            raise RuntimeError('Could not read the NVIDIA GPU name.')
        names.append(f'{number}  {name.value.decode("utf8","replace")}')
    return names


def parse_table(raw, preferred):
    count, = struct.unpack_from('<I',raw)
    result = {}
    for row in range(count):
        addr,idx,mask,flags = struct.unpack_from('<4sI4s10xH',raw,4+24*row)
        ip=ipaddress.IPv4Address(addr)
        if ip.is_loopback or ip.is_unspecified or ip.is_multicast or flags & 0x48:
            continue
        try:
            net=ipaddress.IPv4Network((str(ip),socket.inet_ntoa(mask)),strict=False)
        except ValueError:
            continue
        if net.prefixlen and str(ip) not in result:
            result[str(ip)]=(idx!=preferred,ip.is_link_local,str(net))
    return [(HOST,'')]+[(addr,result[addr][2]) for addr in sorted(result,key=result.get)]


def interfaces():
    api=c.WinDLL('iphlpapi.dll')
    size=c.c_uint32()
    if api.GetIpAddrTable(None,c.byref(size),0)!=122:
        return [(HOST,'')]
    buf=c.create_string_buffer(size.value)
    if api.GetIpAddrTable(buf,c.byref(size),0):
        return [(HOST,'')]
    best=c.c_uint32()
    # Local routing table lookup only. No connection or DNS request.
    api.GetBestInterface(c.c_uint32(0x010200c0),c.byref(best))
    return parse_table(buf.raw,best.value)


def clients_for(host,value):
    ip=ipaddress.IPv4Address(host)
    if ip==ipaddress.IPv4Address(HOST):
        return []
    if ip.is_loopback or ip.is_multicast or ip.is_unspecified:
        raise ValueError('Select an assigned IPv4 address.')
    nets=[ipaddress.IPv4Network(item.strip()) for item in value.split(',')]
    if any(net.prefixlen==0 for net in nets):
        raise ValueError('Choose a trusted subnet.')
    return [str(n) for n in nets]


def dialog_template():
    # Standard DLGTEMPLATE in dialog units. Windows uses the system DPI.
    def wide(s):
        return (s+'\0').encode('utf-16le')
    controls = [
        (130,0,10,11,78,13,100,'Access'),
        (133,0x210103,90,8,216,105,13,''),
        (130,0,10,34,78,13,103,'Allowed clients'),
        (129,0x810080,90,31,216,15,14,''),
        (130,0,10,55,78,13,101,'NVIDIA GPU'),
        (133,0x210103,90,52,216,100,10,''),
        (130,0,10,77,78,13,102,'TCP port'),
        (133,0x210102,90,74,216,95,11,''),
        (130,0,10,99,295,14,12,''),
        (130,0,10,118,295,28,104,'Sharing uses unencrypted HTTP without passwords. Only allow trusted clients. Enter IPs or networks separated by commas.'),
        (128,0x10001,133,151,102,18,1,'Approve and install'),
        (128,0x10000,240,151,66,18,2,'Cancel')]
    data = struct.pack('<IIHhhhhHH',0x80c808c0,0,len(controls),0,0,316,179,0,0)
    data += wide('Platewise 2.3.2  |  Windows setup')+struct.pack('<H',9)+wide('Segoe UI')
    for kind,flags,x,y,w,h,i,title in controls:
        data+=b'\0'*(-len(data)%4)
        data+=struct.pack('<IIhhhhHHH',0x50000000|flags,0,x,y,w,h,i,65535,kind)+wide(title)+b'\0\0'
    return data


def review(names, previous, gpu):
    addresses=interfaces()
    host=HOST
    ports=[]

    u = c.WinDLL('user32',use_last_error=True)
    ptr, num, text = c.c_void_p, c.c_ssize_t, c.c_wchar_p
    proc = c.WINFUNCTYPE(num,ptr,c.c_uint,c.c_size_t,num)
    def bind(name, result, *args):
        f=getattr(u,name)
        f.argtypes=args
        f.restype=result
        return f
    send=bind('SendDlgItemMessageW',num,ptr,c.c_int,c.c_uint,c.c_size_t,ptr)
    get=bind('GetDlgItemTextW',c.c_uint,ptr,c.c_int,text,c.c_int)
    put=bind('SetDlgItemTextW',c.c_int,ptr,c.c_int,text)
    end=bind('EndDialog',c.c_int,ptr,num)
    alert=bind('MessageBoxW',c.c_int,ptr,text,text,c.c_uint)
    show=bind('DialogBoxIndirectParamW',num,ptr,ptr,ptr,proc,num)
    focus=bind('SetForegroundWindow',c.c_int,ptr)
    output=[]
    errors=[]
    def port_value(hwnd):
        buf=c.create_unicode_buffer(64)
        get(hwnd,11,buf,len(buf))
        raw=buf.value.strip()
        return int(raw) if raw.isascii() and raw.isdigit() and len(raw)<=5 else 0
    control=bind('GetDlgItem',ptr,ptr,c.c_int)
    enable=bind('EnableWindow',c.c_int,ptr,c.c_int)
    def fill(hwnd,item,values,selected=0):
        send(hwnd,item,0x14b,0,None)
        for value in values:
            send(hwnd,item,0x143,0,c.create_unicode_buffer(str(value)))
        if values:
            send(hwnd,item,0x14e,selected,None)
    def select_host(hwnd,index):
        nonlocal host,ports
        host,network=addresses[index]
        enable(control(hwnd,14),int(host!=HOST))
        put(hwnd,14,network or 'Local computer only')
        ports=choices(previous,host)
        fill(hwnd,11,ports)
        put(hwnd,12,f'Browser address    http://{host}:{ports[0]}' if ports else 'Type another available TCP port.')
    def client_text(hwnd):
        value=c.create_unicode_buffer(1024)
        get(hwnd,14,value,len(value))
        return value.value
    @proc
    def event(hwnd,msg,w,l):
        try:
            if msg==0x110:
                fill(hwnd,13,['This PC only']+['Share on the network   '+h for h,_ in addresses[1:]])
                fill(hwnd,10,names,gpu)
                send(hwnd,14,0xc5,1000,None)
                select_host(hwnd,0)
                focus(hwnd)
                return 1
            if msg==0x10 or (msg==0x111 and w&65535==2):
                end(hwnd,0)
                return 1
            if msg!=0x111:
                return 0
            item=w&65535
            if item==13 and w>>16==1:
                index=send(hwnd,13,0x147,0,None)
                if 0<=index<len(addresses):
                    select_host(hwnd,index)
                return 1
            if item==11 and w>>16 in (1,5):
                index=send(hwnd,11,0x147,0,None)
                port=ports[index] if w>>16==1 and 0<=index<len(ports) else port_value(hwnd)
                put(hwnd,12,f'Browser address    http://{host}:{port}' if 1024<=port<=65535 else 'Enter a port from 1024 to 65535.')
                return 1
            if item==1:
                index=send(hwnd,10,0x147,0,None)
                port=port_value(hwnd)
                if not (0<=index<len(names) and available(port,host)):
                    alert(hwnd,'Select a GPU and an available port from 1024 to 65535.','Check settings',48)
                    return 1
                try:
                    networks=clients_for(host,client_text(hwnd))
                except ValueError:
                    alert(hwnd,'Enter valid IPs or CIDR networks, for example 10.1.2.0/24.','Check clients',48)
                    return 1
                output.append([host,port,index,networks])
                end(hwnd,1)
                return 1
            return 0
        except Exception as exc:
            errors.append(exc)
            end(hwnd,0)
            return 1
    template=c.create_string_buffer(dialog_template())
    result=show(None,template,None,event,0)
    if errors:
        raise errors[0]
    if result==-1:
        raise c.WinError(c.get_last_error())
    return output[0] if result==1 else None


def pick():
    old=config.parent.parent/'PlatewiseGPU'/'listener.json'
    previous=None
    gpu=0
    try:
        saved=json.loads(old.read_text())
        if saved:
            previous=saved[1]
        if len(saved)>2 and type(saved[2]) is int:
            gpu=saved[2]
    except (OSError,ValueError,TypeError,IndexError,KeyError):
        pass
    names=devices()
    result=review(names,previous,gpu if 0<=gpu<len(names) else 0)
    if result is None:
        raise SystemExit(2)
    config.write_text(json.dumps(result))


def load():
    host,port,gpu,networks=json.loads(config.read_text())
    if clients_for(host,",".join(networks))!=networks or type(port) is not int or not 1024<=port<=65535 or type(gpu) is not int or gpu<0:
        raise ValueError('Invalid Windows settings. Run setup again.')
    return host,port,gpu,networks
