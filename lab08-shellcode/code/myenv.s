section .text
global _start

_start:
    xor eax, eax

    ; Build "aaa=1234\0"
    push eax
    push "1234"
    push "aaa="
    mov esi, esp

    ; Build "bbb=5678\0"
    push eax
    push "5678"
    push "bbb="
    mov edi, esp

    ; Build exactly "cccc=1234\0" (no trailing space)
    push eax
    push "1234"
    sub esp, 5
    mov dword [esp], 0x63636363
    mov byte [esp+4], 0x3d
    mov ebp, esp

    ; Build "/usr/bin/env\0"
    push eax
    push "/env"
    push "/bin"
    push "/usr"
    mov ebx, esp

    ; argv = {"/usr/bin/env", NULL}
    push eax
    push ebx
    mov ecx, esp

    ; envp = {"aaa=1234", "bbb=5678", "cccc=1234", NULL}
    push eax
    push ebp
    push edi
    push esi
    mov edx, esp

    ; execve(command, argv, envp)
    mov al, 0x0b
    int 0x80