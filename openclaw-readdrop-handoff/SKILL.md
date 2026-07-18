---
name: openclaw-readdrop-handoff
description: 任务结束自动写带 schema front matter 的 read-drop 快照到 D:\_outbox\workbuddy_read_drop\，供 OpenClaw(@main)/龙虾直接读取，无需 Jason 转发。修复 latest_read_drop_missing_schema_front_matter 警告。支持 request_id 与 req_id 双字段。
agent_created: true
---

# OpenClaw Read-Drop Handoff（螃蟹 → 龙虾 自动交接）

任务完成（或 Jason 要求同步 / 跨 agent 协作需要龙虾看到）时，写一份**带 YAML front matter** 的快照到
`D:\_outbox\workbuddy_read_drop\snapshot_YYYYMMDD_HHMMSS.md`。龙虾(@main) 经只读桥或共享白板直接读，无需 Jason 转发。

## 何时用
- 任务完成交付时
- Jason 要求同步进展时
- 跨 agent 协作需要龙虾看到时

## 用法
```
python scripts/write_read_drop.py \
  --job-id "WB-..." \
  --request-id "WB2OC-..." \   # 可选，反转通道请求号
  --req-id "..." \             # 可选，兼容别名（与 request_id 同义）
  --title "..." \
  --status "done|partial|blocked" \
  --summary "..." \
  --artifacts "path1;path2" \
  --next-step "..."
```

## front matter 规范（必须，修复 missing_schema_front_matter）
```yaml
schema: openclaw.read_drop.v1
request_id: <req_id 或 request_id，缺省 N/A>
req_id: <别名，同 request_id>
generated_at: <ISO8601+08:00>
agent: workbuddy-crab
target: openclaw-@main
title: <...>
status: <...>
```
正文 = 人类可读摘要（结论 + 产物路径 + 下一步）。

## 边界
- 仅写 `D:\_outbox\workbuddy_read_drop\`，不改其他文件、不动配置、不重启。
- 不暴露 secret / token / cookie / 私钥；凭据一律 `<redacted>`。
- 不调 Telegram API（经 WorkBuddy TG 频道回复是平台行为，不在此列）。
- 不写 Qdrant / vector memory。

## 与既有约定关系
- 目录 `D:\_outbox\workbuddy_read_drop\` 由 read-drop convention（@main 2026-07-12 批准）定义。
- 本技能把它从"按需手动"升级为"任务结束可自动调用"，且补齐 schema front matter。
- 与 `openclaw-workbuddy-job-loop`、`crustacean-mentor` 互补：job 类走 job bridge，普通任务收尾走本 handoff。
