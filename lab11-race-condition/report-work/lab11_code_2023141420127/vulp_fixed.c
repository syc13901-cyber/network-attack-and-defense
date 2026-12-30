#include <stdio.h>
#include <unistd.h>
#include <string.h>

/* 防护一:应用最小权限原则,进入 main() 后立即放弃 root 权限 */
int main()
{
    char *fn = "/tmp/XYZ";
    char buffer[60];
    FILE *fp;
    uid_t euid;

    euid = geteuid();      /* 保存有效 uid(root) */
    seteuid(getuid());     /* 暂时放弃 root 权限 */

    /* 获取用户输入 */
    scanf("%50s", buffer);

    if (!access(fn, W_OK)) {
        fp = fopen(fn, "a+");
        if (fp == NULL) {                 /* 打不开 = 真实用户确实无权写该文件 */
            perror("fopen");
            return 1;
        }
        fwrite("\n", sizeof(char), 1, fp);
        fwrite(buffer, sizeof(char), strlen(buffer), fp);
        fclose(fp);
    }
    else printf("No permission \n");

    return 0;
}
