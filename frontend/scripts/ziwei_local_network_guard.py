"""非 AI 浏览器验收专用。拒绝后端一切外部连接，并记录任何尝试。"""
import ipaddress
import os
from pathlib import Path
import socket

original_connect = socket.socket.connect


def local_connect(sock, address):
    host = address[0]
    try:
        allowed = ipaddress.ip_address(host).is_loopback
    except ValueError:
        allowed = host == "localhost"
    if not allowed:
        Path(os.environ["ZIWEI_NETWORK_ATTEMPTS"]).write_text("external connection attempted", encoding="utf8")
        raise RuntimeError("Non-AI acceptance forbids external connections")
    return original_connect(sock, address)


socket.socket.connect = local_connect
