# 复习网站构建与验证脚本

本目录归档期末复习网站 [`wlgfjs-review-2026-m7igcb`](https://github.com/syc13901-cyber/wlgfjs-review-2026-m7igcb) 的生成、QA 与部署辅助脚本，内容取自本地工作区的 `_build/`。仅收录本人编写/整理的脚本、配置和项目笔记，不包含第三方依赖、临时解压文件与测试站点副本。

## 文件说明

| 文件 | 说明 |
|------|------|
| `build_daily_site.py` | 从 `90+备考/` 的日程生成每日学习页、任务链接与 `data/schedule.js` |
| `build_study_site.py` | 生成首页、资料库、报告页等站点页面 |
| `build_moim_page.py` | 生成 moim 复习提纲专题页 |
| `build_source_reading.py`、`source_reading_deep.py` | 生成读源码任务的逐行详解页 |
| `verify_*.py`、`check_*.py` | 本地与公网一致性验证 |
| `qa_*.mjs`、`cdp_helpers.mjs` | 基于 Chrome DevTools Protocol 的浏览器回归测试 |
| `notes.md` | 实验报告与备考发现笔记 |
| `task_plan.md` | 复习网站项目的阶段、决策与验证记录 |
| `start-local-server.bat` | Windows 下启动本地静态服务器（已去掉原机器上的 Python 绝对路径） |

## 运行前提

- 站点仓库需检出为与本目录同级的 `study-site/`（原工作区中名为 `复习网站/`），因为脚本中保留了原工作区的相对布局。
- Python 3；生成脚本需要 `markdown-it-py`、`pypdf`，报告/文档相关脚本还需要 `python-docx`。
- QA 脚本需要 Node.js、本机 Chrome，以及脚本中默认的 Chrome 路径；远程验证脚本中的代理地址 `127.0.0.1:7897` 也需按实际环境调整。
- 脚本中保留了原工作区的绝对路径（`D:\forcollege\wlgfjs\...`）以及 `_build/` 目录名，换机器运行时需修改各脚本顶部的 `ROOT`、`BUILD`、`SITE` 等常量。

典型流程：先运行 `build_*` 生成站点，再运行 `verify_*` 与 `qa_*` 做回归；修改 `90+备考/` 中的日程后需要重新生成。
