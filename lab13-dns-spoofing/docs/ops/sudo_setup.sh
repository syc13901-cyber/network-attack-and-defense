#!/bin/bash
echo 'seed ALL=(root) NOPASSWD: /usr/bin/docker' > /etc/sudoers.d/lab13-docker
chmod 440 /etc/sudoers.d/lab13-docker
visudo -cf /etc/sudoers.d/lab13-docker
sudo -u seed sudo -n docker ps >/dev/null 2>&1 && echo "NOPASSWD docker OK" || echo "check failed"
mkdir -p /tmp/shots && chmod 777 /tmp/shots