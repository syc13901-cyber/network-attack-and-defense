#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lab13 - 远程 DNS 攻击辅助：把 ip_req.bin / ip_resp.bin 解析出来看
用法：python3 display_dns.py ip_resp.bin
"""
import sys
from scapy.all import *

if len(sys.argv) < 2:
    print("用法: python3 display_dns.py <文件名>")
    sys.exit(1)

with open(sys.argv[1], "rb") as f:
    pkt = IP(f.read())

pkt.show()
