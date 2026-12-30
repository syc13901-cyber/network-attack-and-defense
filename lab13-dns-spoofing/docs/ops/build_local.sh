#!/bin/bash
cd /home/seed/lab13/local || exit 1
{
  echo "=== START $(date)"
  printf 'dees\n' | sudo -S docker-compose build 2>&1
  echo "=== EXIT=$?"
  echo "=== END $(date)"
} > /tmp/build.log 2>&1
