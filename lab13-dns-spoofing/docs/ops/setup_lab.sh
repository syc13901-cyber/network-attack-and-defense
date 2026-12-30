#!/bin/bash
set -e
cd /home/seed
mkdir -p lab13
cd lab13
rm -rf local remote code
tar xzf /tmp/lab13_local.tgz
mv Labsetup local
tar xzf /tmp/lab13_remote.tgz
mv Labsetup remote
tar xzf /tmp/lab13_code.tgz
mv lab13_code code
cp code/*.py code/set_iface.sh local/volumes/ 2>/dev/null || cp code/*.py local/volumes/
cp code/*.py code/*.c remote/volumes/
echo "=== tree"
find . -maxdepth 2 -type d | sort
echo "=== local/volumes"
ls local/volumes
echo "=== remote/volumes"
ls remote/volumes
echo "=== compose files"
ls -l local/docker-compose.yml remote/docker-compose.yml
echo "=== OK"
