# Lab 11 — Race Condition (竞态条件漏洞)

> 课程实验 11 · TOCTOU 竞态条件提权
> 环境：SEED Ubuntu 20.04 虚拟机；`vulp` 为 root 所有的 setuid 程序，攻击者为普通用户 `seed`。

## 实验目标

- 理解竞态条件（race condition）与 TOCTOU（Time-of-Check to Time-of-Use）的成因；
- 利用 `access()` 与 `fopen()` 之间的时间窗口，把普通用户输入写入 `/etc/passwd`，创建 UID 为 0 的账户；
- 分析攻击程序自身的竞态问题，并用 `renameat2(RENAME_EXCHANGE)` 原子交换改进；
- 评估两种防护机制：
  1. 最小权限原则（`seteuid()` 放弃 root）；
  2. Ubuntu 的 `fs.protected_symlinks`。

## 实验环境

| 项目 | 配置 |
|------|------|
| 虚拟机 | SEED Ubuntu 20.04 |
| 漏洞程序 | `vulp.c`：root 所有、`setuid` 位为 `4755` |
| 攻击者 | 普通用户 `seed` |
| 目标文件 | `/etc/passwd` |
| 共享路径 | `/tmp/XYZ`（符号链接） |
| 关键 sysctl | `fs.protected_symlinks`、`fs.protected_regular` |

实验开始前关闭保护：

```bash
sudo sysctl -w fs.protected_symlinks=0
sudo sysctl -w fs.protected_regular=0
```

编译并设置 setuid：

```bash
gcc vulp.c -o vulp
sudo chown root vulp
sudo chmod 4755 vulp
```

## 漏洞原理

`vulp.c` 的关键代码：

```c
scanf("%50s", buffer);
if (!access(fn, W_OK)) {      /* ① 以真实用户 ID 检查 */
    fp = fopen(fn, "a+");     /* ② 以 root 有效用户 ID 打开 */
    fwrite("\n", sizeof(char), 1, fp);
    fwrite(buffer, sizeof(char), strlen(buffer), fp);
    fclose(fp);
}
```

- `access()` 用**真实用户 ID** 判断权限；
- `fopen()` 用**有效用户 ID（root）** 执行操作；
- 两个调用都以字符串 `/tmp/XYZ` 解析路径，但解析发生在不同时刻。

如果攻击者在两次调用之间把 `/tmp/XYZ` 从 `/dev/null` 换成指向 `/etc/passwd` 的符号链接：

1. `access()` 检查的是 `/dev/null`（seed 可写），通过；
2. `fopen()` 打开的是 `/etc/passwd`，且以 root 身份打开；
3. 用户输入被追加进密码文件。

这就是典型的 TOCTOU：危险不仅来自时间窗口，更来自窗口内本不需要的 root 特权。

## 实验内容与结果

### 任务 1：目标选择与“魔法口令”

以 root 身份向 `/etc/passwd` 追加：

```text
test:U6aMy0wojraho:0:0:test:/root:/bin/bash
```

验证：

- `su test` 无需输入口令即可登录；
- 登录后 `id` 显示 `uid=0(root)`，说明 UID 为 0 就是 root，与用户名无关。

验证完成后删除该行。

### 任务 2.A：模拟慢速机器

在 `access()` 与 `fopen()` 之间插入 `sleep(10)`：

```c
if (!access(fn, W_OK)) {
    sleep(10);
    fp = fopen(fn, "a+");
    ...
}
```

攻击步骤：

```bash
ln -sf /dev/null /tmp/XYZ
echo "test:U6aMy0wojraho:0:0:test:/root:/bin/bash" | ./vulp
# 在 10 秒内另开终端执行：
ln -sf /etc/passwd /tmp/XYZ
```

结果：`/etc/passwd` 中出现 `test` 行，攻击成功。这个任务用 sleep 把时间窗口放大，便于观察。

### 任务 2.B：真实竞态攻击

去掉 `sleep()` 后，单次命中概率极低，需要并行、反复尝试：

- 攻击程序 `attack.c` 不断 `unlink()` 旧链接、`symlink()` 新链接，在 `/dev/null` 与 `/etc/passwd` 之间切换；
- 监控脚本 `attack_process.sh` 循环运行 `vulp`，并检查 `/etc/passwd` 是否被修改；
- 两个终端同时运行，直到监控脚本输出 `STOP... The passwd file has been changed`；
- 验证 `su test` 可获得 root。

### 攻击程序自身的竞态与原子交换改进

基础版 `unlink()` + `symlink()` 是两个独立操作，中间存在“链接不存在”的瞬间：

- 目标程序可能在这个瞬间创建一个 root 所有的 `/tmp/XYZ`；
- 由于 `/tmp` 有黏滞位，seed 无权删除他人拥有的文件，攻击程序从此无法操作该路径，攻击永久失败。

改进版 `attack2.c` 使用 `renameat2()` 的 `RENAME_EXCHANGE` 原子交换 `/tmp/XYZ` 与 `/tmp/ABC`：

```c
renameat2(0, "/tmp/XYZ", 0, "/tmp/ABC", RENAME_EXCHANGE);
```

这样链接始终存在，只是指向在 `/dev/null` 与 `/etc/passwd` 之间原子切换，攻击程序自身不再有“链接不存在”的竞态窗口。

### 防护一：最小权限原则

修复版 `vulp_fixed.c`：

```c
seteuid(getuid());   /* 暂时放弃 root 权限 */
fp = fopen(fn, "a+");
if (!fp) { ... }     /* 检查返回值 */
```

`access()` 与 `fopen()` 都在普通用户身份下工作，即使攻击者在窗口内切换链接，`fopen()` 也只能以 seed 权限打开 `/etc/passwd`，写入失败。时间窗口仍然存在，但窗口内已没有可利用的特权。

### 防护二：Ubuntu 内置 `fs.protected_symlinks`

```bash
sudo sysctl -w fs.protected_symlinks=1
```

内核对“全局可写 + 黏滞位”目录（如 `/tmp`）中的符号链接跟随增加了限制：

- 只有当链接所有者与目录所有者相同，或目录所有者与链接目标所有者相同，才允许跟随；
- 攻击者的链接与 `/tmp` 的所有者不一致，目标程序跟随链接时被拒绝，`fopen()` 失败。

结果：攻击不通过，程序打印 `No permission`。

限制：

- 该保护只针对“全局可写 + 黏滞位”目录中的符号链接；
- 如果攻击者自己拥有目录（或能控制目录所有者），保护可能失效；
- 它不能修复程序本身的 TOCTOU 逻辑，只是提高了利用门槛。

## 关键文件

| 文件 | 对应任务 | 说明 |
|------|----------|------|
| [`code/vulp.c`](code/vulp.c) | 任务 1 / 2.B | 存在 TOCTOU 漏洞的 setuid 程序（无 sleep） |
| [`code/vulp_sleep.c`](code/vulp_sleep.c) | 任务 2.A | 在 `access()` 与 `fopen()` 之间加入 `sleep(10)` |
| [`code/attack.c`](code/attack.c) | 任务 2.B | 基础版攻击：反复 `unlink()`/`symlink()` 切换 `/tmp/XYZ` |
| [`code/attack2.c`](code/attack2.c) | 任务 2.B 改进 | 用 `renameat2(RENAME_EXCHANGE)` 原子交换 |
| [`code/vulp_fixed.c`](code/vulp_fixed.c) | 防护一 | `seteuid(getuid())` 放弃 root，并检查 `fopen` 返回值 |
| [`code/attack_process.sh`](code/attack_process.sh) | 任务 2.B | 循环运行 `vulp` 并监控 `/etc/passwd` |
| [`code/input.txt`](code/input.txt) | 任务 2 | 要写入密码文件的 test 账户记录 |
| [`code/README.md`](code/README.md) | — | 原始代码包说明与使用步骤 |
| [`docs/Race_Condition_cn.pdf`](docs/Race_Condition_cn.pdf) | — | SEED 竞态条件实验手册（中文） |
| [`docs/实验要求-11-竞态条件漏洞实验.docx`](docs/实验要求-11-竞态条件漏洞实验.docx) | — | 课程实验要求 |
| [`docs/Labsetup.zip`](docs/Labsetup.zip) | — | 实验环境包 |
| [`docs/walkthrough.md`](docs/walkthrough.md) | — | 逐步操作指南 |

## 结果与观察

- 任务 1：手动添加 `test` 行后，`su test` 无需口令即可获得 root，证明攻击目标可行；
- 任务 2.A：在 10 秒窗口内切换链接，`/etc/passwd` 被成功写入；
- 任务 2.B：基础版攻击在反复尝试后命中，监控脚本输出 `STOP`；
- 改进版：`renameat2` 原子交换消除了攻击程序自身的竞态窗口，攻击更稳定；
- 防护一：`seteuid` 修复后攻击失败，窗口仍在但无特权可用；
- 防护二：`fs.protected_symlinks=1` 后攻击失败，打印 `No permission`。

## 防御与思考

1. **最小权限原则**：只在真正需要特权的操作上短暂提升权限，操作完立即放弃；
2. **避免 TOCTOU**：不要用“先检查路径、再按路径打开”的模式；使用 `open()` + `O_NOFOLLOW`、`fstat()` 校验文件描述符，或直接在已打开的文件描述符上操作；
3. **符号链接保护**：开启 `fs.protected_symlinks`、`fs.protected_regular`、`fs.protected_hardlinks`；
4. **安全目录**：使用 `mkdtemp()` 创建私有临时目录，避免在 `/tmp` 根下使用可预测文件名；
5. **代码审计**：重点检查 `access()`/`stat()` 后再 `open()`/`fopen()` 的代码路径。

## 安全说明

本实验在 SEED Ubuntu 20.04 虚拟机内完成，`vulp`、攻击程序和测试账户均为本地实验环境，未对任何真实系统或生产环境进行提权操作。实验结束后应删除 `/etc/passwd` 中的 `test` 行、`/tmp/XYZ`、`/tmp/ABC` 及编译产物。
