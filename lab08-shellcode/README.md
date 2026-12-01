# Lab 08 — Shellcode Writing (Shellcode 编写)

> 课程实验 08 · SEED Shellcode Lab
> 环境：SEED Ubuntu 20.04 虚拟机；工具：`nasm`、`gcc`、`ld`、`objdump`。

## 实验目标

- 理解 Shellcode 的作用：在代码注入攻击中作为载荷，调用 `execve` 启动 shell 或执行命令；
- 掌握编写 Shellcode 的两个核心问题：
  1. 机器码中不能出现 `0x00`（`strcpy` 等字符串函数会截断）；
  2. 如何定位命令字符串、参数数组等数据的地址；
- 学习两种典型的数据寻址方式：
  - **栈寻址**：运行时把字符串/数组压入栈，用 `esp` 获取地址；
  - **代码段寻址**：把数据放在 `call` 指令之后，利用 `call` 把返回地址压栈，`pop` 后得到数据地址；
- 编写 32 位和 64 位 Shellcode，并检查机器码不含零字节。

## 实验环境

| 项目 | 配置 |
|------|------|
| 虚拟机 | SEED Ubuntu 20.04（x86_64） |
| 汇编器 | `nasm` |
| 编译/链接 | `gcc`、`ld`（32 位需 `-m32`） |
| 反汇编 | `objdump -d` |
| 测试 | 把 Shellcode 嵌入 C 测试程序，编译运行 |

## 关键文件

| 文件 | 说明 |
|------|------|
| [`code/mysh.s`](code/mysh.s) | 32 位基础 Shellcode：`execve("/bin//sh", ["/bin//sh", NULL], NULL)` |
| [`code/mybash.s`](code/mybash.s) | 32 位 `execve("/bin/bash", ...)`，用逐字节压栈避免 `0x00` |
| [`code/myargv.s`](code/myargv.s) | 32 位 `execve("/bin//sh", ["/bin//sh", "-c", "ls -la", NULL], NULL)`，演示 argv 数组构造 |
| [`code/myenv.s`](code/myenv.s) | 32 位 `execve("/usr/bin/env", ...)`，演示 envp 数组构造 |
| [`code/myenv2.s`](code/myenv2.s) | 32 位 `call`/`pop` 寻址：数据放在 `call` 之后，运行时取地址 |
| [`code/mybash64.s`](code/mybash64.s) | 64 位 `execve("/bin/bash", ...)`，使用 `syscall` 与 `rdi/rsi/rdx` 传参 |
| [`docs/实验要求-8-shellcode编写实验.docx`](docs/实验要求-8-shellcode编写实验.docx) | 课程实验要求 |

> 课程下发文件的标题写作“实验9：shellcode编写实验”，与仓库中的 lab08 编号存在课程编号差异；本目录按课程提交物顺序命名为 lab08。

## 实验内容

### 任务 1：基础 Shellcode

编写 32 位 Shellcode，执行：

```c
execve("/bin//sh", ["/bin//sh", NULL], NULL);
```

关键点：

- `xor eax, eax` 得到 0，用于字符串结尾和 `envp=NULL`；
- `push eax` 压入 `\0`，再 `push "//sh"`、`push "/bin"`，用 `esp` 得到字符串地址；
- `argv = {command, NULL}` 压栈，`ecx` 指向 argv；
- `eax=11`（`execve` 系统调用号），`int 0x80` 触发。

### 任务 2：把字符串和数组放入代码段

用 `call`/`pop` 技巧定位数据：

```asm
    jmp short two
one:
    pop ebx          ; ebx 指向 call 之后的字符串
    ...
two:
    call one
    db "/usr/bin/envXPPP"
    dd 0x41414141
    dd 0x42424242
```

`call one` 会把下一条指令的地址（即字符串起始地址）压入栈，`pop ebx` 后即可用 `ebx` 访问数据。数据与代码在同一段中，不需要运行时压栈。

### 任务 3：64 位 Shellcode

64 位 Linux 的 `execve` 调用约定：

- 系统调用号放在 `rax`（`execve` = 59）；
- 参数依次放在 `rdi`、`rsi`、`rdx`；
- 使用 `syscall` 而不是 `int 0x80`。

```asm
    xor rax, rax
    push rax
    mov byte [rsp], 0x68          ; 'h'
    mov rbx, 0x7361622f6e69622f    ; "/bin/bas"
    push rbx
    mov rdi, rsp                  ; "/bin/bash"
    push rax
    push rdi
    mov rsi, rsp                  ; argv
    xor rdx, rdx                  ; envp = NULL
    mov al, 0x3b                  ; 59
    syscall
```

要求：

- 生成恰好 9 字节的 `/bin/bash` 字符串（不含结尾 `\0` 之外的冗余）；
- 检查机器码中不含 `0x00`；
- 能通过测试程序成功启动 bash。

## 结果与观察

- 32 位与 64 位 Shellcode 均能成功执行 `execve`，启动 shell 或执行命令；
- 通过 `objdump -d` 检查机器码，确认没有 `0x00` 字节；
- 两种数据寻址方式各有取舍：
  - 栈寻址：代码短，但依赖栈可写、可执行；
  - 代码段寻址：数据与代码在一起，适合栈不可执行的场景；
- 64 位下寄存器传参与 `syscall` 指令是主要差异；32 位下 `ebx/ecx/edx` + `int 0x80`。

## 编译与测试

32 位：

```bash
nasm -f elf32 mysh.s -o mysh.o
ld -m elf_i386 mysh.o -o mysh
./mysh
```

64 位：

```bash
nasm -f elf64 mybash64.s -o mybash64.o
ld mybash64.o -o mybash64
./mybash64
```

检查零字节：

```bash
objdump -d mysh | grep -i '00'
```

把 `.text` 段提取为 C 数组后，可用测试程序验证 Shellcode 在内存中执行。

## 防御与思考

- NX/DEP：栈和堆不可执行，阻断栈上 Shellcode；
- ASLR/PIE：提高 Shellcode 地址预测难度；
- CET/Shadow Stack：限制返回地址篡改与 ROP/JOP；
- 输入边界检查与安全函数，消除溢出入口；
- Shellcode 检测：IDS/杀软可通过特征码、异常系统调用序列识别；
- 本实验的 Shellcode 仅用于本地测试程序，不针对真实服务。

## 安全说明

本实验在 SEED Ubuntu 20.04 虚拟机内完成，Shellcode 只在本人编写的测试程序中执行，未对任何外部服务或第三方系统使用。
