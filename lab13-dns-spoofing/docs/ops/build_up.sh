#!/bin/bash
cd /home/seed/lab13/local || exit 1
printf 'dees\n' | sudo -S docker-compose build > /tmp/build.log 2>&1
echo "BUILD_EXIT=$?" >> /tmp/build.log
printf 'dees\n' | sudo -S docker-compose up -d >> /tmp/build.log 2>&1
echo "UP_EXIT=$?" >> /tmp/build.log
sleep 5
printf 'dees\n' | sudo -S docker ps --format '{{.ID}}  {{.Names}}  {{.Status}}' >> /tmp/build.log 2>&1
