#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }

echo "=== 清空 BIND 缓存"
c local-dns-server-10.9.0.53 rndc flush

echo "=== 用户容器重新解析"
c user-10.9.0.5 dig www.example.com

echo "=== 缓存内容"
c local-dns-server-10.9.0.53 rndc dumpdb -cache
c local-dns-server-10.9.0.53 grep -n "www.example.com" /var/cache/bind/dump.db | head -5
echo "=== DONE"
