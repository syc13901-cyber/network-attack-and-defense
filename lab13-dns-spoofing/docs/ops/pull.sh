#!/bin/bash
printf 'dees\n' | sudo -S docker pull handsonsecurity/seed-server:bind > /tmp/pull.log 2>&1
echo "EXIT=$?" >> /tmp/pull.log
