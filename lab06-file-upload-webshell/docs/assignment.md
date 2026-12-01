# Lab 06 作业题目

> 来源：课程实验要求（根据实验报告中的“作业题目”与实验步骤整理）。

使用 [upload-labs 靶场](https://github.com/c0ny1/upload-labs)，完成指定七个关卡。通过阅读校验代码、观察上传请求和响应、对比文件上传前后的变化，理解前端校验、文件类型校验、文件名过滤和服务器解析配置之间的关系。在此基础上，编写一个用于实验验证的简易 PHP WebShell，并分析上传漏洞的防护方法。

## 指定关卡

| 关卡 | 校验类型 | 绕过要点 |
|------|----------|----------|
| Pass01 | 前端 JavaScript 白名单 | 禁用 JS 或直接改包 |
| Pass02 | `Content-Type` MIME 校验 | 伪造文件部分的 `Content-Type` |
| Pass03 | 扩展名黑名单 | 使用 `.php3` 等未覆盖后缀 |
| Pass04 | 黑名单 + 原始文件名保存 | 上传 `.htaccess` 改变解析规则 |
| Pass06 | 扩展名黑名单、无 `trim` | 文件名末尾加空格（Windows 保存时去掉） |
| Pass11 | 删除式文件名过滤 / 保存路径 | 双写重组，或 `%00` 截断保存路径 |
| Pass14 | `getimagesize()` 图片校验 | 图片马 + 文件包含 |

## WebShell 要求

- 以 `simple-backdoor.php` 为基础改写；
- 参数名改为 `lab6cmd`；
- 输出固定标识 `LAB6_WEBSHELL_OK_20261017`；
- 使用 `passthru($cmd . " 2>&1")` 让 stderr 可见；
- 能在 upload-labs 的上传目录中执行 `whoami` 等命令。

## 验收要点

- 能说明每一关的校验代码位置与校验类型；
- 能解释客户端校验、MIME 校验、黑名单、解析配置各自的局限；
- 能说明 `.htaccess` 生效的三个前提（`mod_php`、`AllowOverride All`、`AccessFileName`）；
- 能说明图片马为什么需要配合文件包含才能执行；
- 所有测试仅限本地 `localhost` 靶场。
