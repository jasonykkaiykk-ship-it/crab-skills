---
name: wsl2-direct-fs-access
description: Read (and, only when explicitly authorized, write) files inside the OpenClaw (龙虾) WSL2 Ubuntu-22.04 filesystem from the Windows-side WorkBuddy (螃蟹) agent, bypassing the frequently-empty `\\wsl.localhost` network mount. Use whenever you must verify what 龙虾 actually has on disk — skills, config, logs, file timestamps — for claim-vs-verified checks. The `\\wsl.localhost` mount is often EMPTY even while WSL is running, so never trust it for verification.
agent_created: true
---

# WSL2 直读（螃蟹 → 龙虾磁盘）

龙虾网关跑在 **WSL2 Ubuntu-22.04**，真实配置在 `/home/jason2ykk/.openclaw`。
Windows 侧 `C:\Users\jason\.openclaw` 是**影子配置**，对被运行的网关**零影响**（双配置分裂坑 7/13–7/14 已踩并修复）。

## ⚠️ 核心坑：`\\wsl.localhost` 挂载常空

即使 WSL 在跑，`\\wsl.localhost\Ubuntu-22.04\home\...` 经常返回空目录，`stat`/`ls` 报
`No such file`。**不要用它做核实**——会让你误判"龙虾无此文件/技能"。改用直读命令：

## 直读（推荐，绕过挂载）

```bash
# 列龙虾全部 skills
wsl -d Ubuntu-22.04 -- bash -c "ls -la /home/jason2ykk/.openclaw/skills/"

# 看某目录 mtime（claim-vs-verified 关键：判断"本来就有 vs 刚导入"）
wsl -d Ubuntu-22.04 -- bash -c "ls -la --time-style=full-iso /home/jason2ykk/.openclaw/skills/<name>"

# 内容级 grep（核实高风险词是否真出现在代码里，而非只出现在 frontmatter 描述）
wsl -d Ubuntu-22.04 -- bash -c "grep -rn 'restart\|secret\|gateway' /home/jason2ykk/.openclaw/skills/<name>/"

# 读整个文件
wsl -d Ubuntu-22.04 -- bash -c "cat /home/jason2ykk/.openclaw/skills/<name>/SKILL.md"
```

WSL 内部能看到 Windows 盘：`/mnt/c/`、`/mnt/d/`。

## 写操作（谨慎，默认禁止）

螃蟹对龙虾**无执行权**。除非 Jason 明确授权 **且** 走反转通道 + @main 批准，否则**不要**写龙虾磁盘。
确需写时（如反转通道批准后的受控迁移），用：

```bash
wsl -d Ubuntu-22.04 -- bash -c "cp -r /mnt/d/source_dir /home/jason2ykk/.openclaw/skills/<name> && chmod -R go-w /home/jason2ykk/.openclaw/skills/<name>"
```

## 验证清单

- 直读后**对比 mtime**：曾误判"导入成功"，实际龙虾那 5 个技能 mtime 早于导入时间 → 本来就有，复制是 no-op，净增益 0。
- 任何写操作后，再用直读**回读确认**落盘。

## Companion skills

- `openclaw-skill-import-audit` — 用本技巧核实龙虾侧技能是否真缺。
- `openclaw-wsl2-maintenance` — 重启/重载龙虾网关（不同操作，别混用）。
- `openclaw-reverse-request-gate` — 越界写必须走此闸门。
