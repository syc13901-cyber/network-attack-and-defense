#!/bin/bash
D="sudo -S"
c() { local ctr="$1"; shift; printf 'dees\n' | $D docker exec "$ctr" "$@" 2>&1; }
echo "=== DNS ?????? resolv"
c local-dns-server-10.9.0.53 ip route
c local-dns-server-10.9.0.53 cat /etc/resolv.conf
echo "=== DNS ?? -> ????"
c local-dns-server-10.9.0.53 dig @198.41.0.4 . NS +short +time=5 | head -3
echo "=== DNS ?? -> example.com ??"
c local-dns-server-10.9.0.53 dig @199.43.133.53 www.example.com A +short +time=5
echo "=== DNS ?? -> ???"
c local-dns-server-10.9.0.53 dig @192.5.6.30 com. NS +short +time=5 | head -2
echo "=== ??????????"
c seed-router ip -br addr
c seed-router cat /proc/sys/net/ipv4/ip_forward
echo "=== ???? -> ?? DNS ???"
c user-10.9.0.5 cat /etc/resolv.conf
