#include <stdio.h>
#include <unistd.h>
#include <string.h>

/* 任务 2.A:在 access() 与 fopen() 之间加入 sleep(10),模拟慢速机器 */
int main()
{
    char *fn = "/tmp/XYZ";
    char buffer[60];
    FILE *fp;

    /* 获取用户输入 */
    scanf("%50s", buffer);

    if (!access(fn, W_OK)) {                      /* ① 以真实用户 ID 检查 */
        sleep(10);                                /* 模拟慢速机器:10 秒时间窗口 */
        fp = fopen(fn, "a+");                     /* ② 以 root 有效用户 ID 打开 */
        fwrite("\n", sizeof(char), 1, fp);
        fwrite(buffer, sizeof(char), strlen(buffer), fp);
        fclose(fp);
    }
    else printf("No permission \n");
}
