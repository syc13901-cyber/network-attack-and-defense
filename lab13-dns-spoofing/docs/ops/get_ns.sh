#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }

echo "=== .com 委派给 example.com 的 NS（含胶水）"
c local-dns-server-10.9.0.53 dig @192.35.51.30 example.com. NS +noall +answer +additional +time=5

echo "=== cdn.cloudflare.net 的 NS（含胶水）"
c local-dns-server-10.9.0.53 dig @192.35.51.30 cdn.cloudflare.net. NS +noall +answer +additional +time=5

echo "=== 只用 A 记录"
c local-dns-server-10.9.0.53 dig @192.35.51.30 example.com. NS +noall +additional +time=5 | awk '$4=="A"{print $5}'
echo "=== DONE"
