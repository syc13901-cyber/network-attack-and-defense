section .text
global _start

_start:
    xor rax, rax

    ; Reserve zeroed bytes and write the final 'h'
    push rax
    mov byte [rsp], 0x68

    ; Push "/bin/bas" before "h\0..." to form "/bin/bash"
    mov rbx, 0x7361622f6e69622f
    push rbx
    mov rdi, rsp

    ; argv = {"/bin/bash", NULL}
    push rax
    push rdi
    mov rsi, rsp

    ; envp = NULL
    xor rdx, rdx

    ; execve syscall number on x86-64 Linux: 59 (0x3b)
    mov al, 0x3b
    syscall