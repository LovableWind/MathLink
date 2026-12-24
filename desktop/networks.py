"""Read Windows interface names and addresses via IP Helper. No subprocesses."""
from ctypes import (Structure, POINTER, c_uint8, c_uint32, c_uint64, c_void_p, c_int,
                    c_wchar_p, cast, byref, create_string_buffer, string_at)
import os
import socket

from app import lan_ips, private, LOCAL


class Address(Structure):
    pass


Address._fields_ = [('header', c_uint64), ('next', POINTER(Address)),
                    ('sockaddr',c_void_p), ('length',c_int)]


class Adapter(Structure):
    pass


Adapter._fields_=[('header',c_uint64),('next',POINTER(Adapter)),('name',c_void_p),
                  ('first',POINTER(Address)),('anycast',c_void_p),('multicast',c_void_p),
                  ('dns',c_void_p),('suffix',c_wchar_p),('description',c_wchar_p),
                  ('label',c_wchar_p),('mac',c_uint8*8),('maclen',c_uint32),
                  ('flags',c_uint32),('mtu',c_uint32),('kind',c_uint32),('up',c_uint32)]


def windows():
    import ctypes
    fn=ctypes.WinDLL('iphlpapi.dll',winmode=0x800).GetAdaptersAddresses
    fn.argtypes=[c_uint32,c_uint32,c_void_p,c_void_p,POINTER(c_uint32)]
    fn.restype=c_uint32
    n=c_uint32(16384)
    for _ in range(3):
        buf=create_string_buffer(n.value)
        code=fn(socket.AF_INET,0xe,None,buf,byref(n))
        if code!=111:
            break
    if code:
        return
    ptr=cast(buf,POINTER(Adapter))
    while ptr:
        a=ptr.contents
        ptr=a.next
        if a.up!=1:
            continue
        u=a.first
        while u:
            addr=u.contents
            u=addr.next
            if addr.sockaddr and addr.length>=8:
                raw=string_at(addr.sockaddr,8)
                if int.from_bytes(raw[:2],'little')==socket.AF_INET:
                    yield (socket.inet_ntoa(raw[4:8]),a.label or a.description or '网络',a.kind)


def choices():
    route=lan_ips()
    found={}
    if os.name=='nt':
        try:
            for ip,label,kind in windows():
                if private(ip):
                    found[ip]=(label,kind)
        except (OSError,ValueError,AttributeError):
            pass
    for ip in route:
        found.setdefault(ip,('本地网络',0))
    def priority(ip):
        label,kind=found[ip]
        virtual=any(x in label.lower() for x in ['virtual','vethernet','vmware','vbox','wsl','docker','tailscale','vpn'])
        return (kind!=71,virtual,ip!=next(iter(route),None))
    result=[]
    for ip in sorted(found,key=priority):
        label,kind=found[ip]
        result.append(dict(ip=ip,name=label,wifi=kind==71))
    result.append(dict(ip=LOCAL,name='仅本机',wifi=False))
    return result
