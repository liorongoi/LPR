"""Linux network setup. A listener must use a specific assigned IPv4 address."""
import ipaddress

def settings(ip, clients):
    address = ipaddress.IPv4Address(ip)
    if address.is_unspecified or address.is_multicast or int(address)==0xffffffff:
        raise ValueError('Use the IPv4 address assigned to the server interface.')
    networks = [ipaddress.IPv4Network(s.strip()) for s in clients.split(',')]
    return address, networks
