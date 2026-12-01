#include <stdio.h>
#include <string.h>

unsigned char data[320] = {
    [0 ... 319] = 0x41
};

#define X (data + 32)
#define Y (data + 160)

void benign_code(void)
{
    puts("Benign code executed.");
}

void malicious_code(void)
{
    puts("Malicious code executed (simulated).");
}

int main(void)
{
    if (memcmp(X, Y, 128) == 0)
        benign_code();
    else
        malicious_code();

    return 0;
}
