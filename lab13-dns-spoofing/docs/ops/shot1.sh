#!/bin/bash
export DISPLAY=:0 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
cat > /tmp/c1.txt <<'EOF'
dig ns.attacker32.com
dig www.example.com
dig @ns.attacker32.com www.example.com
EOF
pkill -f LAB13-TEST 2>/dev/null
gnome-terminal --maximize --title="Lab13 - user 10.9.0.5" -- \
  bash -c "script -q -c 'docker exec -it user-10.9.0.5 bash' /dev/null < /tmp/c1.txt; sleep 300" >/tmp/gt2.log 2>&1 &
sleep 6
echo started