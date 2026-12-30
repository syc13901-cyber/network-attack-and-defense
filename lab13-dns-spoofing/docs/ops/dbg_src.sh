#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }

echo "=== 1. 不同源地址到 10.9.0.53 的路由选择"
for s in 172.64.32.162 173.245.58.162; do
  echo "--- from $s"
  ip route get 10.9.0.53 from $s 2>&1
done

echo "=== 2. 策略路由表"
ip rule show 2>&1 | head -15

echo "=== 3. 发一个 src=172.64.32.162 的包，看抓不抓得到"
c local-dns-server-10.9.0.53 pkill tcpdump
printf 'dees\n' | $D docker exec -d local-dns-server-10.9.0.53 tcpdump -i eth0 -n -s0 -w /tmp/cap3.pcap 'udp and port 33333'
sleep 1
python3 - <<'PY'
from scapy.all import *
for src in ["172.64.32.162","173.245.58.162"]:
    p = IP(src=src, dst="10.9.0.53")/UDP(sport=53, dport=33333)/DNS(id=0x1234, qr=1, aa=1,
        qdcount=1, ancount=1, qd=DNSQR(qname="test1.example.com"),
        an=DNSRR(rrname="test1.example.com", type="A", ttl=60, rdata="9.9.9.9"))
    send(p, verbose=0)
    print("sent from", src)
PY
sleep 2
c local-dns-server-10.9.0.53 pkill -INT tcpdump
sleep 1
c local-dns-server-10.9.0.53 tcpdump -r /tmp/cap3.pcap -nn 2>&1 | head -10
echo "=== DONE"
