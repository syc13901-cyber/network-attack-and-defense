#include <stdio.h>

unsigned char xyz[320] = {
    [0 ... 319] = 0x41
};

int main(void)
{
    for (int i = 0; i < 320; i++)
        printf("%02x", xyz[i]);

    printf("\n");
    return 0;
}