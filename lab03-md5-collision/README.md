# Lab 03 — MD5 Collision (MD5 碰撞)

> 课程实验 03 · 密码学哈希攻击
> 环境：SEED Ubuntu 20.04 虚拟机；工具：`md5collgen`、`bless`、`gcc`、`cmp`、`md5sum`。

## 实验目标

- 理解 MD5 碰撞的含义：两个不同文件可以具有相同的 MD5 值；
- 使用 `md5collgen` 生成具有相同 MD5 的碰撞块；
- 把碰撞块注入可执行文件，构造“MD5 相同但内容不同”以及“MD5 相同但行为不同”的两个程序；
- 认识 MD5 不适合用于完整性校验与数字签名的原因。

## 实验环境

| 项目 | 配置 |
|------|------|
| 虚拟机 | SEED Ubuntu 20.04（x86_64） |
| 工具 | `md5collgen`、`bless`（十六进制编辑器）、`gcc`、`cmp`、`md5sum` |
| 语言 | C |

## 实验内容

### 任务 a：生成两个 MD5 相同的文件

```bash
make            # 编译 md5collgen
./md5collgen -p prefix.bin -o out1.bin out2.bin
md5sum out1.bin out2.bin
cmp out1.bin out2.bin
```

观察结果：

- `md5sum` 输出相同；
- `cmp` 返回非 0，说明文件内容不同；
- 用 `bless` 对比两个文件，可以看到：
  - `0x00–0x3F` 两个文件逐字节相同；
  - `0x40–0x7F` 开始出现少量差异，差异字节呈固定差值（如 `0xEB → 0xF6`、`0x36 → 0x2B`），并带有进位/不进位的组合；
  - `0x80–0xBF` 又完全相同，这是碰撞的“收尾块”。

### 任务 b：相同 MD5、不同输出的两个可执行文件

以 [`code/task3.c`](code/task3.c) 为模板：

```c
unsigned char xyz[320] = { [0 ... 319] = 0x41 };

int main(void) {
    for (int i = 0; i < 320; i++)
        printf("%02x", xyz[i]);
    printf("\n");
    return 0;
}
```

流程：

1. 编译 baseline，找到数组中 320 个 `0x41` 在文件中的真实偏移；
2. 以 64 字节对齐选择碰撞块起点，把前缀切出来；
3. 用 `md5collgen` 生成两个 128 字节碰撞块 P、Q；
4. 分别把 P、Q 拼回数组位置，得到两个可执行文件；
5. 验证 MD5 相同、`cmp` 不同、运行输出不同。

实际结果：

- 两个可执行文件的 MD5 都是 `1cad92dfe701bd78ed49213b0c9d150c`；
- `cmp` 返回 1（文件不同）；
- 运行输出不同。

### 任务 c：相同 MD5、不同行为的两个可执行文件

以 [`code/task4.c`](code/task4.c) 为模板：

```c
unsigned char data[320] = { [0 ... 319] = 0x41 };
#define X (data + 32)
#define Y (data + 160)

void benign_code(void)    { puts("Benign code executed."); }
void malicious_code(void) { puts("Malicious code executed (simulated)."); }

int main(void) {
    if (memcmp(X, Y, 128) == 0)
        benign_code();
    else
        malicious_code();
    return 0;
}
```

构造：

- `good = prefix + P + suffix`，程序中 `X=P`、`Y=P`，`memcmp` 相等，执行 `benign_code()`；
- `alternate = prefix + Q + suffix`，程序中 `X=Q`、`Y=P`，`memcmp` 不等，执行 `malicious_code()`；
- P、Q 是 `md5collgen` 针对同一前缀生成的两个碰撞块，长度相同，后续 suffix 相同，因此两个文件 MD5 相同。

实际结果：

- `good` 与 `alternate` 大小相同：17136 字节；
- MD5 相同：`82a9751799563d0f210c9d664c353623`；
- `./good` 输出 `Benign code executed.`；
- `./alternate` 输出 `Malicious code executed (simulated).`。

## 关键文件

| 文件 | 说明 |
|------|------|
| [`code/task3.c`](code/task3.c) | 320 字节全 `0x41` 数据区模板，用于构造“相同 MD5、不同输出”的可执行文件 |
| [`code/task4.c`](code/task4.c) | `memcmp(X, Y, 128)` 分支模板，用于构造“相同 MD5、不同行为”的可执行文件 |
| [`docs/assignment.md`](docs/assignment.md) | 课程作业题目与验收要点 |

> 说明：仓库保留的是课程提供的模板源码；实际生成的 `prefix`、`P/Q` 碰撞块、`good`/`alternate` 二进制未纳入版本控制（可由 `md5collgen` 重新生成）。

## 踩坑与经验

1. **不能把碰撞块直接写进 C 数组再编译两次**：编译器会改变 `.data` 的布局与对齐填充，数组起点与文件注入点不对齐，重编译后碰撞块位置会变。正确做法是先编译出 baseline，再在已定型的二进制中按真实偏移注入。
2. **源码中的 `xyz[200]` 不等于文件中的连续 200 字节**：数组之间可能有对齐填充（实测两个数组地址相差 224 字节，而数组本身只有 200 字节）。必须先用 baseline 找到数组在文件中的真实偏移，再按 64 字节边界选择碰撞块起点。
3. **把数组改成 320 字节**：更容易用连续的 `0x41` 定位数据区，也给 128 字节碰撞块留出足够余量。
4. **检查文件是否真的生成**：曾因数据区长度判断错误导致 `prefix`/`suffix` 没有生成，后续命令却继续执行，最终得到空文件。要用 `ls -l`、`cmp`、程序输出多重验证。

## 防御与思考

- MD5 已不具备抗碰撞性，不能用于数字签名、证书、软件完整性校验；
- 需要完整性保护时应使用 SHA-256/SHA-3 等抗碰撞哈希，或使用 HMAC/数字签名；
- 即使哈希算法安全，也要防止“先给良性样本、后替换为恶意样本”的重放/替换攻击；
- 本实验中的 `malicious_code()` 只输出提示信息，不执行任何破坏性操作。

## 安全说明

本实验在 SEED Ubuntu 20.04 虚拟机内完成，所有文件均为本地实验样本，未对任何外部系统或真实软件分发渠道进行操作。
