section .text
global _start

_start:
    xor eax, eax

    ; Build "ls -la\0"
    push eax
    push " -la"
    push word 0x736c
    mov esi, esp

    ; Build "-c\0"
    push eax
    push word 0x632d
    mov edi, esp

    ; Build "/bin//sh\0"
    push eax
    push "//sh"
    push "/bin"
    mov ebx, esp

    ; argv = {"/bin//sh", "-c", "ls -la", NULL}
    push eax
    push esi
    push edi
    push ebx
    mov ecx, esp

    ; envp = NULL
    xor edx, edx

    ; execve(command, argv, envp)
    mov al, 0x0b
    int 0x80