section .text
global _start

_start:
    jmp short two

one:
    pop ebx
    xor eax, eax

    ; Terminate "/usr/bin/env"
    mov byte [ebx+12], al

    ; argv = {path, NULL}
    mov [ebx+16], ebx
    mov [ebx+20], eax

    ; Terminate "a=11" and "b=22"
    mov byte [ebx+40], al
    mov byte [ebx+45], al

    ; envp = {&"a=11", &"b=22", NULL}
    lea esi, [ebx+36]
    mov [ebx+24], esi
    lea esi, [ebx+41]
    mov [ebx+28], esi
    mov [ebx+32], eax

    lea ecx, [ebx+16]
    lea edx, [ebx+24]

    ; execve(path, argv, envp)
    mov al, 0x0b
    int 0x80

two:
    call one
    db "/usr/bin/envXPPP"
    dd 0x41414141
    dd 0x42424242
    dd 0x43434343
    dd 0x44444444
    dd 0x45454545
    db "a=11Xb=22X"