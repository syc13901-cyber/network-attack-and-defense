# Lab 06 — File Upload & WebShell (文件上传与 WebShell)

> 课程实验 06 · upload-labs 靶场
> 环境：Windows 11 + phpStudy 2014（Apache 2.2.25 / PHP 5.2.17），本地 `http://localhost/`，Burp Suite 抓包。

## 实验目标

- 使用 [upload-labs](https://github.com/c0ny1/upload-labs) 完成指定关卡；
- 通过阅读校验代码、观察上传请求与响应，理解前端校验、MIME 校验、扩展名黑名单、`.htaccess` 解析配置之间的关系；
- 编写一个用于实验验证的简易 PHP WebShell；
- 分析文件上传漏洞的防护方法。

## 实验环境

| 项目 | 值 |
|------|-----|
| 操作系统 | Windows 11（Build 26200） |
| 中间件 | Apache 2.2.25（Win32），phpStudy 2014，`mod_php` |
| PHP | 5.2.17（`php5apache2_2.dll`） |
| 靶场 | upload-labs v0.1，`http://localhost/` |
| 部署位置 | `D:\forcollege\wlgfjs\upload-labs-env\WWW`，上传目录 `WWW\upload\` |
| 关键配置 | `httpd.conf` 第 214 行 `AllowOverride All`；第 442 行 `AddType application/x-httpd-php .php .php3 .phtml` |
| 抓包 | Burp Suite Pro 2025.9.5，`127.0.0.1:8080` |

> 该靶场仅监听本机回环，未对局域网或互联网开放；实验结束后靶场文件已清理。

## 关卡与绕过思路

### Pass01：前端 JavaScript 校验

- 现象：Burp 抓不到上传请求，说明表单 `onsubmit` 在浏览器端就拦截了。
- 校验代码：`checkFile()` 用 JS 白名单只允许 `.jpg|.png|.gif`，不匹配直接 `alert` 并 `return false`。
- 绕过：禁用浏览器 JavaScript，或直接用 Burp 改包，上传 `.php` 文件。
- 结论：**客户端校验只能阻止普通用户误操作，不能作为安全边界**；服务端必须重新校验。

### Pass02：MIME 类型校验

- 校验逻辑：`$_FILES['upload_file']['type']` 必须是 `image/jpeg|png|gif`。
- 绕过：上传合法图片，用 Burp 把文件部分的 `Content-Type` 改成 `image/png`，同时把 `filename` 改成 `lab6_test.php`。
- 关键点：`multipart/form-data` 是请求容器类型，文件部分的 `Content-Type` 是客户端自报的 MIME；服务器不验证文件内容就采信，因此可伪造。

### Pass03：扩展名黑名单

- 校验逻辑：黑名单 `.asp/.aspx/.php/.jsp`，经过 `strtolower`、去点、去 `::$DATA`、`trim`。
- 绕过：上传 `shell03.php3`。黑名单没有覆盖 `.php3`，而 Apache 的 `AddType` 把 `.php3` 也映射到 PHP 处理器。
- 关键点：**“没被黑名单拦截”与“能被服务器执行”是两件事**；前者靠黑名单枚举不全，后者靠 Apache 解析配置。

### Pass04：`.htaccess` 解析配置

- 校验逻辑：超长黑名单，但不拦截 `.htaccess`，且保存时保留原始文件名。
- 绕过：
  1. 上传 `htaccess-payload.txt`，Burp 把 `filename` 改成 `.htaccess`，内容为 `AddType application/x-httpd-php .jpg`；
  2. 再上传 `shell04.jpg`（JPG 头 + PHP 代码）。`.htaccess` 生效后，`.jpg` 被交给 `mod_php` 执行。
- 前提：Apache 加载 `mod_php`、目录 `AllowOverride All`、`AccessFileName` 指向 `.htaccess`。
- 影响范围：仅 `upload/` 目录及子目录，不影响站点其它目录。

### Pass06：大小写与尾随空格

- 校验逻辑：黑名单含常见后缀，`strtolower` 统一转小写，但没有 `trim` 去空格。
- 绕过：文件名末尾加空格，如 `lab6_test.php `。`strrchr` 提取到的扩展名与 `.php` 不一致，黑名单放行；Windows 保存文件时会去掉尾随空格，最终落成 `.php`。
- 关键点：校验逻辑与操作系统文件处理行为的差异，是这类绕过的前提。

### Pass11：双写 / 截断（部署版差异）

- 讲义描述的双写考点：`str_ireplace($deny_ext, "", $file_name)` 只做一轮、非重叠删除。上传 `lab6_test.pphphp`，删除中间的 `php` 后，前面的 `p` 与后面的 `hp` 重新拼成 `php`。
- 实际部署版差异：部署版 Pass-11 是“白名单 + 自定义保存路径”关，页面回显保存路径，服务端实际写入的是截断后的路径；实验中用 `%00` 截断完成（`POST /Pass-11/index.php?save_path=../upload/shell11.php%00`）。
- 结论：黑名单“删除式过滤”会把字符删除变成字符重组，攻击者可以构造交错字符串让过滤器亲手拼出危险扩展名。

### Pass14：图片马 + 文件包含

- 校验逻辑：`getimagesize()` 检测文件是否为结构完整的图片，按真实图片类型决定保存扩展名。
- 绕过：制作“图片马”（合法图片头 + 内嵌 `<?php ... ?>`），上传后通过站点的 `include.php?file=upload/<文件名>` 触发文件包含，PHP 代码被执行。
- 关键点：图片马单独访问时通常只作为图片返回，不会执行；必须配合文件包含漏洞才能触发。

## WebShell

实验以 `simple-backdoor.php` 为底，做了三处适配：

1. 参数名从 `cmd` 改为 `lab6cmd`，降低被通用扫描特征命中的概率；
2. 输出固定标识 `LAB6_WEBSHELL_OK_20261017`，便于截图证明运行的是改写版；
3. 去掉目录切换参数，固定 `passthru($cmd . " 2>&1")`，让 Windows 下的错误信息也能回显。

参考实现见 [`webshell/simple-backdoor-lab6.php`](webshell/simple-backdoor-lab6.php)，说明见 [`webshell/README.md`](webshell/README.md)。

## 关键文件

| 文件 | 说明 |
|------|------|
| [`webshell/simple-backdoor-lab6.php`](webshell/simple-backdoor-lab6.php) | 按实验描述改写的简易 PHP WebShell（仅用于隔离靶场） |
| [`webshell/README.md`](webshell/README.md) | WebShell 参数、用法与安全边界 |
| [`docs/assignment.md`](docs/assignment.md) | 课程作业题目与验收要点 |

## 防御与思考

1. **服务端白名单**：只允许业务需要的扩展名，并同时校验 MIME、文件头和 `getimagesize()`。
2. **重命名与隔离存储**：上传文件使用随机文件名，存储在 Web 根目录之外；需要访问时通过下载脚本读取。
3. **收紧解析配置**：删除未使用的 `AddType`/`AddHandler`（如 `.php3`、`.phtml`），禁止上传目录执行脚本。
4. **禁止 `.htaccess` 覆盖**：上传目录设置 `AllowOverride None`，或直接拦截 `.htaccess` 上传。
5. **内容检测**：对图片做二次渲染/压缩，剥离内嵌的 PHP/HTML；对文件内容做恶意特征扫描。
6. **文件包含防护**：`include`/`require` 使用固定白名单，不接收用户可控路径。

## 安全说明

本实验在本人 Windows 11 主机上的本地 phpStudy 靶场中完成，靶场只监听 `localhost`，未对局域网或互联网开放，也未上传任何真实用户数据。WebShell 仅用于验证上传漏洞的可执行性，实验结束后已清理。
