#define _GNU_SOURCE
#include <stdio.h>
#include <unistd.h>

/* 任务 2.B 改进版:用 renameat2(RENAME_EXCHANGE) 原子交换两条链接 */
int main()
{
    unsigned int flags = RENAME_EXCHANGE;

    /* 两条符号链接只在开始时建立一次 */
    unlink("/tmp/XYZ"); symlink("/dev/null",   "/tmp/XYZ");
    unlink("/tmp/ABC"); symlink("/etc/passwd", "/tmp/ABC");

    /* 循环内只做原子交换:每交换一次,/tmp/XYZ 与 /tmp/ABC 的指向互换 */
    while (1) {
        renameat2(0, "/tmp/XYZ", 0, "/tmp/ABC", flags);
        usleep(100);
    }
    return 0;
}
