# Task Plan: 所有读源码任务 → 关键行指南

## Goal
网站日程里所有读源码任务都要能点进详细讲解：按文件列出关键行号、逐行语法结构、每个参数的含义和赋值理由、必须能答的结论；并给任务内的“逐行详解”锚点、日期保持和 GitHub 行号直达。

## Current Deployment
- Site: https://syc13901-cyber.github.io/wlgfjs-review-2026-m7igcb/
- Source repo: https://github.com/syc13901-cyber/network-attack-and-defense
- Review site commit: `0b409db` (Expand source-reading guide with per-parameter syntax explanations)
- Source repo commit: `b0f26db` (Add lab13 DNS spoofing source code)
- Public guide: `source-reading.html`，顶部导航「源码关键行」

## Phases
- [x] Phase 1: 审查日程中所有源码阅读任务（6 组：12/18 lab02、12/20 lab04、12/25 lab07、12/26 lab08、12/31 lab12、1/1 lab13）
- [x] Phase 2: 给所有文件标关键行和解释，并补 lab05 CSP、lab11 TOCTOU 相关源码
- [x] Phase 3: 生成 source-reading.html + source-reading.css/js（6 组核心 + 2 组补充，27 个文件、65 条行号讲解）
- [x] Phase 4: 把任务中的“关键行讲解”链接接到对应 anchor；index/library/moim 顶部加「源码关键行」
- [x] Phase 5: lab13 源码加入公开源码仓库（之前只存在工作区，GitHub 没有）
- [x] Phase 6: 本地 + 公网全量回归；verify_remote_all；更新 README
- [x] Phase 7: 清理临时文件、完成交付
- [x] Phase 8: 用户反馈“太粗略无帮助” → 逐段增加实际代码片段、语法/参数表（含义 + 为什么这个值）、栈/报文/偏移细节；8 个 deep section、39 段代码、37 张参数表
- [x] Phase 9: 把任务里的链接文案改为「逐行详解」，长详解置于折叠的“GitHub 行号速览”之前；重跑本地 + 公网全量回归

## Decisions Made
- 核心入口：`source-reading.html#lab02|lab04|lab07|lab08|lab12|lab13`；补充入口 `#lab05`、`#lab11`。
- 行号链接指向 `network-attack-and-defense` 仓库 `main` 的 `#L行号` 锚点。
- 任务行中的链接由 `90+备考/01_...md` 生成；`home.js` 给任务窗内 guide 链接和顶部 link 补 `date`，保持当前学习日。
- lab13 源码从本地 `实验13-DNS欺骗实验/lab13_code` 复制为 `lab13-dns-spoofing/code/`，README 实验数由 11 → 12。
- 新增 `_build/build_source_reading.py` 作为页面内容单一来源，详细讲解数据在 `_build/source_reading_deep.py`；修改 `90+备考/01_...md` 后重跑 `build_daily_site.py` / `build_study_site.py`。
- 学习页顶部先显示逐行详解，再是折叠的 GitHub 行号速览；每张表列“语法 / 参数｜含义｜为什么是这个值 / 注意”。
- 关键值都解释来源：SYN 的 seq=1000 等为任意占位；517 为服务端 fread 长度；0x90=NOP；raw socket 权限；BIND referral 的 ancount=0/aa=0 等。

## QA
- qa_source_reading（用户反馈版）：核心 6 组 + 补充 2 组、8 个 deep section、39 段代码、37 张语法/参数表、27 文件、65 个折叠行号条目、57,729 字；全部任务 anchor 存在、任务链接保持 date、桌/手机不溢出、0 failures。
- 全量本地 + 公网回归：qa_source_reading / qa_source_links / qa_moim / qa_new_smoke / qa_split_chat / qa_media_split / qa_migration / qa_note_annotation / qa_images / qa_dateswitch / qa_selected_extra 全部 FAILURES 0。
- `verify_daily_site.py`: OK；`verify_remote_all.py`: REMOTE ALL FILES OK。
- 27 个 GitHub 源文件 HEAD 全部 200（含新增 lab13 attack.c）。

## Errors Encountered
- site verifier 把正文中的 `src="1.2.3.4"` 当成 HTML 属性报错 → 改为 `ip.src = "1.2.3.4"`（加空格），重新构建通过。
- `home.js` 给 source-reading 链接补日期时误改了 viewer 链接赋值 → 已恢复 viewer 行为；guide 链接保持相对 URL 并带 `?date=...#anchor`，QA 复测通过。
- 第一次日期 QA 针对任务窗没生效（任务窗不在 `main`）→ 改为 `document.querySelectorAll`，通过。

## Status
**Completed** — 公网验证通过；最新提交 `0b409db`；源仓库最新提交 `b0f26db`。所有读源码任务已升级为带实际代码片段、逐参数表与赋值理由的逐行语法详解。
