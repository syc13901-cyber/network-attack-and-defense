#!/bin/bash
try() {
  local srv="$1"; local q="$2"; local ty="$3"
  echo "--- dig @$srv $q $ty (time=5 tries=2)"
  out=$(timeout 15 dig @$srv "$q" "$ty" +time=5 +tries=2 2>&1)
  rc=$?
  echo "$out" | grep -E 'status:|ANSWER SECTION|connection timed out|no servers|;; Query time' | head -5
  echo "rc=$rc"
}
try 198.41.0.4  .   NS
try 192.5.5.241 .   NS
try 192.5.6.30  com. NS
try 199.43.133.53 example.com. NS
echo "=== 对比：能通的那个（example.com 权威）"
timeout 15 dig @199.43.133.53 www.example.com A +time=5 +tries=2 2>&1 | grep -E 'status:|Query time|ANSWER SECTION' -A2 | head -8
echo "=== DONE"
