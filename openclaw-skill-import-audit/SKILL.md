---
name: openclaw-skill-import-audit
description: Audit an OpenClaw (龙虾) skill before importing it into WorkBuddy (螃蟹), then migrate it safely to user-level skills. Use when Jason asks to import OpenClaw skills or when you enumerate `~/.openclaw/skills` and pick candidates. Captures the hard-won gotchas: keyword front-matter screening produces FALSE POSITIVES (must do full-source + content-level grep); never infer "龙虾 lacks it" from "螃蟹 has it + PORTABLE" — verify via WSL2 direct read (claim-vs-verified); delete `.git` and OpenClaw-only `hooks/` on migrate; grade P0/P1/P2 and only migrate P2 (or P1 with documented guardrails). Complements `skill-vetter`, `openclaw-assets-to-workbuddy`, `wsl2-direct-fs-access`.
agent_created: true
---

# OpenClaw 技能导入审计 + 迁移

把龙虾(OpenClaw, WSL2)的 skill 审计后迁移到螃蟹(WorkBuddy)用户级 skills。

同框架（SKILL.md / MCP 协议），零改动可移植是**已确认事实**，但每个候选**必须跑完整审计**，
不能凭"螃蟹有 + PORTABLE"就推断"龙虾没有"。

## When to use

- Jason 说"把龙虾的 skill 导入螃蟹" / "盘点龙虾技能出导入/跳过表"。
- 你要判断某个 OpenClaw skill 能否安全进 WorkBuddy。

## 步骤

### 1. 盘点龙虾真实技能（WSL2 直读）

龙虾跑在 WSL2，`\\wsl.localhost` 挂载常空。用直读（见 `wsl2-direct-fs-access` 技能）：

```bash
wsl -d Ubuntu-22.04 -- bash -c "ls -la /home/jason2ykk/.openclaw/skills/"
```

排除 `agents/bench-*/...` 基准夹具；`intel`/`ops` 去重。得到真实技能清单（实测 ~23 个）。

### 2. 可移植性分类（螃蟹侧已有技能）

对螃蟹侧技能做分类（grep 命中 `connector` / `mcp__` / `api_key` / `os.environ` / `oauth` / `telegram`）：

- **PORTABLE**：无硬依赖，可进。
- **LOCKED**：WorkBuddy 专属连接器/密钥依赖，导入即死，跳过。

### 3. ⚠️ claim-vs-verified：先核实龙虾侧到底缺不缺

**不要**凭"螃蟹有 + PORTABLE"推断"龙虾缺"。用 WSL2 直读龙虾 `~/.openclaw/skills/` 全量，对比候选 mtime。

> 实测教训（2026-07-15）：曾误判 9 个净新增，实际仅 4 个龙虾真缺；其余 5 个龙虾 mtime 早于"导入"时间
> → 本来就有，复制是 no-op。净增量 = 螃蟹想给但龙虾**真没有**的那些。

### 4. 全源码审计（关键词初筛必有 false-positive）

用 `skill-vetter`（已装；本机 `skills-security-check` 不可用）做红队，**必须**落到：

- 读完整 `SKILL.md` + `references/` + `scripts/` + `assets/`
- 内容级 grep 高风险词：`restart` / `gateway` / `secret` / `openclaw.json` / `sudo` / `ssh` / `eval` / `exec` / `child_process` / `network` / `pip install --user`
- **关键词命中 ≠ 危险**：`self-improving-agent` 的 frontmatter 命中 `restart`/`secret`，但全代码 + grep 证伪——全是文档叙述；hook 仅读会话 transcript + 写 `.learnings/ERRORS.md`（含脱敏正则 / 截断 200 字 / opt-in 门控 / 失败静默）。从 P1 **复审降级 P2**。

分级：

- **P0** = 阻断（网关内部 / 越权 / 授螃蟹直控龙虾）
- **P1** = 需护栏（禁用 restart / secret 访问 / 强制 `--dry-run`）
- **P2** = 直接迁

### 5. 迁移（用 `openclaw-assets-to-workbuddy` 或手工）

迁到 `C:\Users\jason\.workbuddy\skills\<name>\`（用户级，跨项目复用）。

- **删 `.git`**（700+ 冗余，无必要）
- **删 OpenClaw `hooks/`**（螃蟹无此机制，且装它会改龙虾网关越界，违反反转通道边界）
- 仅留方法论：`SKILL.md` / `references` / `assets`
- `file-organizer-skill` 等会真实移文件的，**必须 `--dry-run` 先行 + 用户确认**

### 6. 验证落盘

- frontmatter `name` 校验；Python 脚本全过 `ast.parse`；bash 过 `bash -n`
- 写审计 + 迁移报告（逐技能：等级 / 动作 / 运行待办）+ 矩阵标 ✅已迁移
- **未碰**龙虾网关 / `openclaw.json` / SOUL / MCP / 系统文件

## 复用经验（沉淀）

- `skills-security-check` 在本机不可用 → 改用已装的 `skill-vetter`。
- 关键词初筛必有 false-positive，**必须全源码 + 内容级 grep** 才算数。
- 跨导入价值：双方同框架、bundle 重叠高，全量互导浪费；选择性导入 + 强制审计。
- claim-vs-verified：**龙虾的"导入成功"声明要落到磁盘时间戳核实**，曾出现声明与磁盘矛盾。

## Companion skills

- `wsl2-direct-fs-access` — 读龙虾侧磁盘、核实 mtime。
- `skill-vetter` — 安装/迁移前审计。
- `openclaw-assets-to-workbuddy` — 结构化一次过迁移。
- `openclaw-reverse-request-gate` — 任何越界操作走此闸门。
