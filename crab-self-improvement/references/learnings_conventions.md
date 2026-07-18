# .learnings 三件套字段约定 (螃蟹侧)

融合来源:
- 龙虾(OpenClaw) self-improvement hook 蓝图 (`_reviews/WB2OC-20260715-235000-learn-openclaw-selfimprove-hook_review.md`)
- 已装 `self-improving-agent` v4.0.0 的 Logging Format

位置: 用户级 `~/.workbuddy/.learnings/`(跨项目共享)。opt-in —— 不存在则自动层不工作。

```text
.learnings/
  LEARNINGS.md
  ERRORS.md
  FEATURE_REQUESTS.md
  REFLECTIONS/
    reflection_YYYY-MM-DD.md
  (crab_sweep.py / crab_reflect.py 在技能 scripts/ 下,不在此目录)
```

---

## LEARNINGS.md

用途: 纠正、洞察、知识缺口、最佳实践。

Header:
```md
# Learnings

Corrections, insights, and knowledge gaps captured during development.

**Categories**: correction | insight | knowledge_gap | best_practice

---
```

Entry:
```md
## [LRN-YYYYMMDD-XXX] <category>

**Logged**: <ISO timestamp>
**Priority**: low | medium | high
**Status**: pending | accepted | resolved
**Area**: <domain>

### Summary
<one concise statement>

### Details
<what happened and why it matters>

### Suggested Action
<future behavior or implementation rule>

### Metadata
- Source: <correction/error/review/request/openclaw_review>
- Related Files: `<path>`, `<path>`
- Tags: tag1, tag2
- Pattern-Key: area.symptom   (recommended, see taxonomy)
```

可选升级标记(被 crab_reflect.py 提取为候选):
```text
PROMOTE-CANDIDATE] <candidate summary>
```
promotion 需 Jason 批准,不自动成规则。

---

## ERRORS.md

用途: 命令失败、集成错误、恢复笔记、预防规则、自动扫掠待办。

Header:
```md
# Errors

Command failures and integration errors.

---
```

手动 entry:
```md
## [ERR-YYYYMMDD-XXX] <short-key>

**Logged**: <timestamp>
**Priority**: low | medium | high
**Status**: pending | resolved
**Area**: <domain>

### Summary
<failure summary>

### Error
```
<actual error message or output (redacted)>
```

### Context
- Command/operation attempted
- Environment details if relevant
- Redacted excerpt (avoid full transcripts / secrets)

### Suggested Fix
<what might resolve this>

### Metadata
- Reproducible: yes | no | unknown
- Related Files: `<path>`
- Pattern-Key: area.symptom
```

自动扫掠 entry(crab_sweep.py 生成, `source: workbuddy-error-sweep`):
```md
## [ERR-YYYYMMDD-NNN] workbuddy_session_sweep

**Logged**: <ISO>
**Priority**: medium
**Status**: pending
**Area**: config

### Summary
Session-end sweep detected N possible error(s)...

### Error
```
<redacted truncated excerpts>
```

### Context
- Detected by crab-self-improvement sweep
- Pattern-Keys: ...

### Suggested Fix
Triage this entry...

### Metadata
- Source: workbuddy-error-sweep
- Pattern-Key: <taxonomy key>
```

维护规则: 待办自动扫掠条目必须 triage;误报可删或标 resolved;真实复发问题按同 Pattern-Key 合并,勿重复。

---

## FEATURE_REQUESTS.md

用途: 用户要求的、当前不存在的能力。

Header:
```md
# Feature Requests

Capabilities requested by user that don't currently exist.

---
```

Entry:
```md
## [FR-YYYYMMDD-NNN] <short-title>

**Logged**: <timestamp>
**Priority**: low | medium | high
**Status**: pending | accepted | rejected | done
**Area**: <domain>

### Request
<what the user wanted>

### Gap
<what is missing now>

### Suggested Path
<safe implementation or intake route>

### Metadata
- Source: <chat/job/review>
- Tags: tag1, tag2
```

---

## Pattern-Key Taxonomy (去重 / 复发计数稳定键)

格式 `area.symptom` —— 两级,小写,连字符(如 `deps.module-not-found`)。generic 足以复发,不含文件名/版本/主机名。

| Area | 范围 | 示例 |
|------|------|------|
| api | 外部 API/服务行为 | api.rate-limit, api.schema-mismatch |
| auth | 凭证/令牌/作用域 | auth.token-expired, auth.missing-scope |
| build | 编译/打包/CI | build.type-error, build.missing-artifact |
| config | 配置文件/环境变量 | config.missing-env, config.invalid-json |
| deps | 包管理器/依赖 | deps.module-not-found, deps.npm-error |
| fs | 文件系统 | fs.no-such-file, fs.permission-denied |
| net | 网络连通 | net.connection-refused, net.timeout |
| runtime | 语言/运行时错误 | runtime.type-error, runtime.python-exception |
| shell | Shell/CLI 机制 | shell.command-not-found, shell.nonzero-exit |
| vcs | Git 等版本控制 | vcs.fatal-error, vcs.merge-conflict |

crab_sweep.py 内置的 13 类匹配(龙虾 taxonomy):
`command not found`→shell.command-not-found · `No such file`→fs.no-such-file · `Permission denied`→fs.permission-denied · `ModuleNotFoundError`→deps.module-not-found · `npm ERR!`→deps.npm-error · `Traceback`→runtime.python-exception · `SyntaxError`→runtime.syntax-error · `TypeError`→runtime.type-error · `Exception`→runtime.exception · `fatal:`→vcs.fatal-error · `exit code`/`non-zero`→shell.nonzero-exit · `error:`/`Error:`/`ERROR:`→runtime.error · `failed`/`FAILED`→runtime.failure

复发处理: 用 `grep -rh "Pattern-Key:" ~/.workbuddy/.learnings/ | sort -u` 复用既有键;命中则更新原条目( bump Recurrence-Count / Last-Seen),勿新建。

---

## Promotion 规则(系统提示反馈)

当全部成立才升级为记忆规则(写入 `~/.workbuddy/MEMORY.md` 或技能):
- Recurrence-Count >= 3
- 跨 >= 2 个不同任务出现
- 在 30 天窗口内

**且需 Jason 显式批准**(hand gate)。promotion 目标写短预防规则(做什么/何时做),非长篇事故记录。
