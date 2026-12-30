#!/bin/bash
export DISPLAY=:0
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
gnome-terminal --window --geometry=100x24+40+40 --title="LAB13-TEST" -- bash -c 'echo HELLO-FROM-LAB13; hostname; ip -br addr | head -3; sleep 90' > /tmp/gt.log 2>&1 &
sleep 5
echo "--- ??"
ps -ef | grep -c gnome-terminal
cat /tmp/gt.log