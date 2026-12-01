# Lab 04 — SQL Injection (SQL 注入)

> 课程实验 04 · Web 注入攻击与防御
> 环境：SEED Ubuntu 20.04 虚拟机 + Docker（`www` + `mysql` 两个容器），仅访问实验内网 `www.seed-server.com`。

## 实验目标

- 理解 SQL 注入的成因：用户输入被直接拼接进 SQL 语句；
- 通过登录绕过、`SELECT` 注入、`UPDATE` 注入修改数据；
- 观察 MySQL/PHP 接口对多语句的限制；
- 学习用 Prepared Statement 修复注入漏洞。

## 实验环境

| 组件 | 说明 |
|------|------|
| 虚拟机 | SEED Ubuntu 20.04 |
| 容器 | `www`（Apache + PHP）、`mysql`（MySQL） |
| 靶场 | `http://www.seed-server.com`（Docker 内网 `10.9.0.5` / `10.9.0.6`） |
| 数据库 | `sqllab_users`，员工表 `credential` |
| 工具 | 浏览器、`curl`、`docker-compose exec` |

启动方式（在 `code/Labsetup` 目录）：

```bash
dcbuild
dcup
dockps
```

## 实验内容与结果

### 1. 登录绕过（任务 2.1）

在登录页输入：

```text
Username: admin' or 1=1#
Password: x
```

`#` 注释掉后面的密码判断，`or 1=1` 使 WHERE 条件恒真，直接以 admin 身份登录并看到全部员工信息。

### 2. `SELECT` 注入与多语句限制（任务 2.3）

```bash
curl -G 'http://www.seed-server.com/unsafe_home.php' \
  --data-urlencode "username=admin'; SELECT 1;#" \
  --data-urlencode "Password=x"
```

结果没有像 `or 1=1#` 那样返回全部员工信息。查看后端代码：

```bash
docker-compose exec www grep -nE 'query|multi_query' /var/www/SQL_Injection/unsafe_home.php
```

发现使用的是单条语句接口，而不是允许执行多条语句的 `multi_query()`。因此附加的 `SELECT 1` 没有执行。这说明：**限制多语句只能提高利用门槛，不能修复 SQL 注入本身**。

### 3. `UPDATE` 注入（任务 3.1–3.3）

在“修改资料”页面的可注入字段（如 nickname）输入：

| 任务 | Payload | 效果 |
|------|---------|------|
| 3.1 修改自己的工资 | `', salary=999999 WHERE name='Alice';#` | Alice 工资变为 999999 |
| 3.2 修改他人工资 | `', salary=1 WHERE name='Boby';#` | Boby 工资被改为 1 |
| 3.3 修改他人密码 | `', Password=SHA1('boby123') WHERE name='Boby';#` | 可用 `boby123` 登录 Boby |

`UPDATE` 注入比 `SELECT` 注入危害更大：它不仅能读数据，还能改工资、改密码，直接影响业务完整性。

### 4. 防御（任务 4）

把后端拼接 SQL 的代码改为 Prepared Statement（参数化查询），重新启动容器后：

- 登录页输入 `admin' or 1=1#` 不再能绕过；
- 正常账号仍可登录；
- 注入字符串被当作普通数据，不再改变 SQL 结构。

## 关键文件

| 文件/目录 | 说明 |
|-----------|------|
| [`code/Labsetup`](code/Labsetup) | 官方 Docker 靶场（`docker-compose.yml`、`image_www`、`image_mysql`） |
| [`docs/payloads.md`](docs/payloads.md) | 实验中使用的注入 Payload 与说明 |
| [`docs/assignment.md`](docs/assignment.md) | 课程作业题目与验收要点 |

## 防御与思考

1. **Prepared Statement / 参数化查询**是根本修复方式：SQL 结构与用户数据分离，输入中的引号、注释符、关键字都只作为数据。
2. 最小权限：Web 应用连接数据库的账号不应有 `DROP`、任意表更新等权限。
3. 输入校验与类型约束只能作为纵深防御，不能替代参数化查询。
4. 关闭不必要的多语句执行、详细错误回显，降低信息泄露。
5. 对关键字段（工资、密码）增加服务端权限校验与审计日志。

## 安全说明

本实验在 SEED Ubuntu 20.04 虚拟机的 Docker 内网中完成，靶场与数据库均为课程提供的本地容器，未对任何真实网站或生产数据库进行注入测试。
