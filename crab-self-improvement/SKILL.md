---
name: crab-self-improvement
description: "螃蟹(WorkBuddy)侧自动兜底反思层 —— 弥补原本'靠自觉写 memory'的漏写风险。在龙虾(OpenClaw) self-improvement hook 机制蓝图上复刻:session-end 自动扫错(crab_sweep.py) + 每日只读反思汇总(crab_reflect.py),落到用户级 ~/.workbuddy/.learnings/。Use when: (1) 任务结束想自动捕获本轮错误, (2) 每日想汇总 learnings/errors 计数与升级候选, (3) 配置螃蟹的持续改进回路。互补于已装的 self-improving-agent 技能(后者提供手动记录约定,本技能补上自动扫掠与反思)。"
version: "1.0.0"
metadata:
  origin: "replicated from OpenClaw self-improvement hook (review WB2OC-20260715-235000-learn-openclaw-selfimprove-hook)"
---

# Crab Self-Improvement (自动兜底反思层)

螃蟹(WorkBuddy)原本只有三层 memory + 每轮系统提醒来沉淀经验——**质量高但依赖自觉,漏写就丢**。龙虾(OpenClaw)靠常驻 `self-improvement` hook 在 session-end 自动扫错落盘,不写也漏不掉。

本技能把龙虾的机制**复刻到螃蟹侧**,补上两块自动能力。来源是龙虾在反向请求 `WB2OC-20260715-235000-learn-openclaw-selfimprove-hook` 中返回的完整蓝图(见 `_reviews/` 对应文件)。

## 三层设计(对齐龙虾)

1. **Bootstrap 提醒(替代注入)**:WorkBuddy 没有 `agent:bootstrap` hook 事件,改为在用户级 `~/.workbuddy/MEMORY.md` 常驻一段提醒(已写入),每次会话都进上下文——任务后写 `.learnings`、跑 sweep/reflect、promotion 需 Jason 批准。
2. **Session-end 扫错(sweep)**:任务结束或手动触发时,扫近期记录(项目 memory 日log / 指定 transcript / 直接 `--text`)中的 13 类错误模式,红脱敏 + 截断 + 去重,append 到 `~/.workbuddy/.learnings/ERRORS.md`。
3. **每日反思(reflect)**:统计 LEARNINGS/ERRORS/FEATURE_REQUESTS 的 `##` 条目数 + MEMORY.md 行数(>200 告警)+ PROMOTE-CANDIDATE 提取,写入 `REFLECTIONS/reflection_YYYY-MM-DD.md`(仅建议)。

## 调用命令(用 managed python)

```bash
PY="C:/Users/jason/.workbuddy/binaries/python/versions/3.13.12/python.exe"
SK="C:/Users/jason/.workbuddy/skills/crab-self-improvement/scripts"

# 任务结束扫错(默认扫项目 memory 日log)
"$PY" "$SK/crab_sweep.py"

# 直接喂错误行(手动)
"$PY" "$SK/crab_sweep.py" --text "Error: permission denied
fatal: repository not found"

# 指定 transcript / 起始日期
"$PY" "$SK/crab_sweep.py" --transcript path/to/log.jsonl --since 2026-07-01

# 每日反思
"$PY" "$SK/crab_reflect.py"

# 只预览不落盘
"$PY" "$SK/crab_sweep.py" --dry-run
```

## 安全红线(来自龙虾蓝图,强制执行)

- **opt-in**:`.learnings/` 不存在时两脚本静默跳过,绝不自动创建/篡改。
- **只 append**:ERRORS.md / reflection 绝不覆盖;缺失时建标准 header。
- **写前红脱敏**:`api_key/token/secret/password/authorization=...`、`Bearer`、`ghp_`、`github_pat_`、`xoxb-`、`AKIA`、JWT、长不透明串一律 `<redacted>`。
- **限量**:单次最多 5 条摘录,每条 ≤200 字符;跳过运行内重复与已录条目。
- **reflection 仅建议**:脚本绝不自动改 skills / memory / config / protocol;promotion 需 **Jason 批准**。
- **自身故障自吞**:脚本任何异常都不抛出、不破坏其他流程。
- 不读密钥、不改配置、不重启网关、不跑 `--fix`、不碰龙虾侧文件。

## 与 self-improving-agent 的关系

已装的 `self-improving-agent` v4.0.0 是 OpenClaw-only 构建,其 hook 启用命令(`openclaw hooks enable`)对 WorkBuddy 无效。它提供的**手动记录约定**(LRN/ERR/FEAT 条目格式、Pattern-Key taxonomy、promotion 规则)本技能直接复用(见 `references/learnings_conventions.md`)。本技能只补它缺的**自动扫掠 + 每日反思**两块。

## 字段约定

三件套字段约定见 `references/learnings_conventions.md`(融合龙虾蓝图 + self-improving-agent)。

## 维护

- 数据都在 `~/.workbuddy/.learnings/`(用户级,跨项目共享,类比 OpenClaw 的 `~/.openclaw/workspace/.learnings/`)。
- 升级本技能或调模式时,改 `scripts/` 即可;`.learnings/` 是用户数据,删除前先审阅。
