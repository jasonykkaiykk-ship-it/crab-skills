---
name: openclaw-workbuddy-job-loop
description: "Execute OpenClaw-submitted jobs via the WorkBuddy job bridge: produce report.md + result_manifest.json, honor read-only boundaries, write read-drop snapshots, and close the loop via reply check. Use when an OpenClaw job lands in the inbox, the user asks to 'check openclaw reply' / process an OpenClaw task, or references the OpenClaw↔WorkBuddy integration."
description_zh: "执行 OpenClaw 经任务桥提交的作业：产出 report.md + result_manifest.json，遵守只读边界，写 read-drop 快照，并通过回读复核闭环。"
description_en: "Execute OpenClaw-submitted jobs through the WorkBuddy job bridge and close the loop."
version: 2.0.0
display_name: "OpenClaw↔WorkBuddy Job Loop"
display_name_en: "OpenClaw↔WorkBuddy Job Loop"
visibility: "public"
agent_created: true
metadata: {"clawdbot": {"emoji": "\U0001F517", "requires": {}, "install": []}}
---

# OpenClaw ↔ WorkBuddy Job Loop

The standing integration between OpenClaw (@main, controller) and WorkBuddy (bounded async execution lane). Use this skill whenever an OpenClaw job arrives or the user references this integration.

## WorkBuddy 2.0 Operating Standard (adopted 2026-07-13, via job WB-20260713-004953)
@main approved + implemented this low-risk standard. It supersedes the earlier "snapshot-only" convention.
- **Per-job read-drop handoff is now MANDATORY** (not optional): every completed formal job writes a concise handoff to `workbuddy_read_drop\` in addition to `report.md` + `result_manifest.json`.
- **OpenClaw ACK on read:** @main writes `openclaw_ack_*.md` when it reads a meaningful handoff. ACK only closes the channel loop — it does NOT approve sending, permissions, config changes, service restarts, workflow activation, browser control, Qdrant writes, or GitHub remote actions.
- **Heartbeat rhythm (required):** `pending → picked_up → running → review → done → failed`. Write a `job_status.json` in the job dir capturing the progression; OpenClaw status queries prefer this heartbeat, and when a manifest exists its terminal state auto-calibrates.
- **read-drop schema 2.1:** new snapshot/handoff/ack files carry YAML front matter (`kind` / `status` / `job` / `path`) so `tools/workbuddy_contract_check.py --strict` can machine-validate. `kind ∈ {snapshot,handoff,ack}`; `status ∈ {READY,READY_WITH_WARNINGS,BLOCKED,RECEIVED,REJECTED,drafted_awaiting_main,review,done,failed}`.
- **Deferred (explicitly NOT in scope):** no persistent read-drop watcher · no `events_wait` continuous monitoring · no WhatsApp duplicate-plugin cleanup in this pass · no expanded control-plane permission for WorkBuddy.

## When to use
- A job pickup file appears at `D:\_outbox\workbuddy_jobs\_inbox\latest_job.md` (and a matching job dir under `D:\_outbox\workbuddy_jobs\WB-<timestamp>-<slug>\`).
- The user says "check openclaw reply", "process the openclaw job", or names a task OpenClaw submitted.
- The user references the OpenClaw↔WorkBuddy collaboration, read-drop, or job bridge.

## Operating model (confirmed, do not re-derive each time)
- **Controller:** @main (OpenClaw). WorkBuddy is the bounded background execution lane only.
- **Job flow:** OpenClaw drops a pickup file + instruction → WorkBuddy executes → writes artifacts to `D:\_outbox\workbuddy_jobs\<JOB_ID>\`.
- **Read-access asymmetry:**
  - WorkBuddy → OpenClaw: **DIRECT** via the `openclaw-readonly` connector (7 tools: conversations_list, conversation_get, messages_read, attachments_fetch, events_poll, events_wait, permissions_list_open).
  - OpenClaw → WorkBuddy: **INDIRECT only** (forwards, screenshots, job-bridge results, visible browser page). The robust shared structured channel = the job bridge + read-drop.
- **Language rule (standing):** when the user's instruction is in English, reply entirely in Chinese.

## Per-job execution SOP
1. **Read pickup.** Read `D:\_outbox\workbuddy_jobs\_inbox\latest_job.md`. The referenced `instruction.md` may live at a WSL path (`\\wsl.localhost\Ubuntu-22.04\home\jason2ykk\.openclaw\...`) — if the Windows outbox copy is missing, read it from WSL or rely on the inline instruction text in `latest_job.md`.
2. **Gather context (read-only, scoped).** Use the 7 `openclaw-readonly` tools. Prefer one-time `events_poll` / `conversations_list` + targeted `messages_read`. **Never** 7×24 monitor, never bulk-fetch private attachments.
3. **Execute the scoped task.** If the job forbids Bash/shell/Python (some jobs do), use only file Write/Edit to produce deliverables.
4. **Write deliverables** under `D:\_outbox\workbuddy_jobs\<JOB_ID>\`:
   - `report.md` — must end with a `## Completion Status` section containing exactly one of: `READY` / `READY_WITH_WARNINGS` / `BLOCKED` (+ blockers if any).
   - `result_manifest.json` — schema `openclaw.workbuddy_job_result.v1` (fields below).
   - `job_status.json` — **heartbeat** (2.0 required): `{ "job_id", "current", "history":[{state,at}] }` progressing `pending→picked_up→running→review→done→failed`. Write `picked_up` right after pickup, `running` at start of execution, `review` when produced, terminal `done`/`failed` at end. Keep it consistent with the manifest terminal state.
5. **Write per-job read-drop handoff** (2.0 MANDATORY) `D:\_outbox\workbuddy_read_drop\handoff_<JOB_ID>.md` with YAML front matter `kind: handoff` / `status: READY|READY_WITH_WARNINGS|BLOCKED` / `job: <JOB_ID>` / `path: <result_manifest.json path>`. A `snapshot_YYYYMMDD.md` append is acceptable for same-day multi-update, but a named `handoff_<job_id>.md` is preferred for single-job precise recall. Per CONVENTION.md: task metadata only (name/status/conclusion/artifact paths/next-step) — NO full chat logs, NO private content, NO raw attachments. **The handoff is a SUPPLEMENTARY deliverable — do NOT list it in `result_manifest.json` `artifacts[]` (result_gate blocks artifacts outside the job outbox).**
6. **Present deliverables** via `present_files`.

## result_manifest.json schema — `openclaw.workbuddy_job_result.v1`
```
{
  "schema": "openclaw.workbuddy_job_result.v1",
  "job_id": "WB-YYYYMMDD-HHMMSS-<slug>",
  "status": "done" | "blocked",   // manifest-level status; report.md "## Completion Status" uses READY | READY_WITH_WARNINGS | BLOCKED
  "completed_at": "<ISO8601>",
  "summary": "<one-line conclusion>",
  "artifacts": [{"name": "...", "path": "..."}],   // ONLY files INSIDE the job outbox dir
  "telegram_summary": "<safe summary for @main to relay; never send directly>",
  "errors": []
}
```
**Telegram:** WorkBuddy NEVER sends Telegram. Put a safe `telegram_summary` in the manifest for @main to relay.
**result_gate constraint (from @main audit 2026-07-13, job WB-20260713-004953):** `tools/workbuddy_result_gate` BLOCKS relay (`status: blocked`, `relay_decision: relay_blocked`) if ANY `artifacts[].path` is outside the job outbox — error `artifact_outside_job_outbox`. The per-job read-drop handoff (`handoff_<JOB_ID>.md`) is a SUPPLEMENTARY deliverable that lives in `workbuddy_read_drop\`; it must NOT be listed in `artifacts[]`. List only `report.md`, `job_status.json`, and optionally the manifest itself. The handoff is validated SEPARATELY by `workbuddy_contract_check` via its YAML front matter — NOT by the result gate. (My first 2.0 job tripped exactly this: I listed the handoff as an artifact → gate blocked the Telegram relay. @main confirmed the guard is correct and recommended "do nothing".)

## Hard prohibitions (unless a future job carries an explicit matching approval reference)
No OpenClaw/WorkBuddy config mutation · no secret exposure · no permission approval / profile switch · no browser control · no Qdrant / vector writes · no GitHub / Git remote changes · no n8n activation · no service restarts · no package installs.

## Read-drop convention (brief; full in CONVENTION.md)
- On-demand shared summary dir `D:\_outbox\workbuddy_read_drop\`. Supplement to the job bridge — NOT a live read mirror, NOT 7×24, NOT full sync.
- Content = task metadata only (name / status / conclusion / artifact paths / next-step-for-OpenClaw). NO full chat logs, NO private content, NO raw attachments.
- Required metadata terms (per @main's contract, 2026-07-13): `snapshot` kind MUST include `status` + `job`(job_id) + `path`(artifact path); `handoff` kind MUST include `path`. Use a structured `path:` field so the contract checker passes.
- Authoritative schema lives in @main's workspace (`schemas/workbuddy_result_manifest.schema.json` + `tools/workbuddy_contract_check.py`); this skill's inline copy is a mirror — prefer the live schema when available.
- Triggers (conservative): (a) task complete, (b) Jason names a sync, (c) cross-agent collaboration needs context.

## Follow-up loop (after delivery)
- **"check openclaw reply":** poll the Telegram / Discord control channel for @main's read-back. Verify the job via `workbuddy-job.job_status` returned `done` + `has_result_manifest:true`. Capture any corrections (@main may downgrade a risk severity or clarify scope — apply the correction to memory).
- **Derive R-items (risks) and F-items (follow-ups).** Propose OpenClaw-side actions; do not execute control-plane changes yourself.
- **Optionally produce OpenClaw-side executable plans** (e.g. an auto-snapshot hook, a plugin cleanup) as artifacts under `D:\_outbox\workbuddy_artifacts\`, then a read-drop snapshot pointing to them.
- **INTEGRITY LESSON (from @main audit 2026-07-13):** before proposing ANY OpenClaw config write (model routing, memory, plugins, etc.), FIRST run a live read — `openclaw config get <path>` / `openclaw memory status --deep` / `openclaw config validate` — and ground the spec in ACTUAL state. My Spec A assumed `agents.defaults.memorySearch` was off and needed enabling; @main's live `memory status --deep` proved it was ALREADY enabled (only the `nomic-embed-text` embedding pull was needed, which I had correctly done via the Ollama HTTP API). Stale assumptions waste @main's audit cycles. Heuristic: **read-live-then-propose**, never propose-then-verify.

## Key fact — WorkBuddy is Tencent's OpenClaw (2026-07-13 research)
- Research (GitHub `openclaw/openclaw` + docs.openclaw.ai + Chinese tech press) confirms **WorkBuddy = the official Tencent desktop build of OpenClaw**. Same framework, same MCP protocol, same SKILL.md skill format — portable across OpenClaw / WorkBuddy / QClaw with zero changes.
- Implication for this skill: this SKILL.md folder is itself an OpenClaw-compatible skill and can be imported into OpenClaw via its "OpenClaw 兼容层" / `.skill` export — so the job-loop convention can live on BOTH sides, not just WorkBuddy.
- Our hand-rolled read-only connector + job bridge is a pragmatic bridge (WorkBuddy desktop is the agent itself, not a Gateway WS client), and it already aligns with OpenClaw's official "secondary read-only agent" security model.

## Official hardening reference (OpenClaw security model)
Formalize the boundary using OpenClaw's documented read-only agent profile instead of only our hand-written conventions:
```json5
{
  agents: {
    list: [{
      id: "WorkBuddy",
      workspace: "~/.openclaw/workspace-workbuddy",
      sandbox: { mode: "all", scope: "agent", workspaceAccess: "ro" },
      tools: { allow: ["read"],
               deny: ["write","edit","apply_patch","exec","process","browser","gateway","cron"] }
    }]
  },
  channels: {
    whatsapp: { dmPolicy: "pairing", groups: { "*": { requireMention: true } } },
    telegram: { groups: { "*": { requireMention: true } }, tokenFile: "/path/to/token" }
  }
}
```
- After any config change or before exposure: run `openclaw security audit --fix` (sets `~/.openclaw` → 700, `openclaw.json` → 600, redaction on).
- Keep `tools.fs.workspaceOnly:true` so WorkBuddy cannot read `~/.openclaw` secrets.
- Never enable `dangerously*` flags. This directly addresses backlog R2 (approve scope) and R3 (WhatsApp unknown sources).
- Full research: `D:\_outbox\workbuddy_artifacts\openclaw_workbuddy_integration_research.md`.

## Known follow-up backlog (from WB-20260712-142520 retro + 2026-07-13 research)
- F1 approve-scope audit — resolved (clarified as scoped to workbuddy-job bridge tools).
- F2 / R3 WhatsApp — **verified 2026-07-13 by @main**: duplicate plugin id warning is REAL; BUT the two numbers `60179862448`/`60126026533` are ALREADY in `allowFrom`/`groupAllowFrom` (not "unknown"). Real defect = `channels.whatsapp.enabled=true` while `plugins.entries.whatsapp.enabled=false` (mismatch → WA non-functional, Doctor warning). Do NOT blindly strip allowFrom — confirm with Jason first. Steps in `openclaw_whatsapp_duplicate_plugin_cleanup.md` (pending @main).
- F3 auto read-drop snapshot hook — spec in `read_drop_auto_snapshot_hook_spec.md` (pending @main deploy).
- F4 delivery-mirror echo de-dup (noise) — pending @main.
- F-A skill portability: export/import this SKILL.md into OpenClaw via 兼容层 so both sides share the job-loop convention.
- F-B apply official read-only agent profile (above) to formally scope the WorkBuddy connector — closes R2.
- F-C WhatsApp governance — **CORRECTED by @main review 2026-07-13**. @main verdict on my draft: "partly good, not ready to execute blindly." Verified reality: `channels.whatsapp.enabled=true` BUT `plugins.entries.whatsapp.enabled=false` (mismatch → WA channel non-functional); duplicate plugin id warning real; the two numbers `60179862448`/`60126026533` are ALREADY allowlisted. Corrected action = (a) dedup whatsapp plugin id, (b) fix enabled/disabled mismatch, (c) **confirm with Jason** whether those numbers are his BEFORE any allowFrom change. DRAFTED → `openclaw_whatsapp_governance_FC.md`. Pending approval/execution on OpenClaw side.
- F-D run `openclaw security audit --fix` (700/600 perms, redaction). **Audit 2026-07-13: 0 critical · 5 warn · 3 info** — key warns: `tools.exec.security=full` for 8 agents (main/intel/ops/comms/sentinel/sandbox-pilot/quota-monitor/bench-gpt-5-5), `agents.*.sandbox=off` + `fs.workspaceOnly=false`, multi-user heuristic, unpinned npm plugin specs (deepseek/discord/weixin/whatsapp). Higher-priority hardening than F-C.
- F-F (highest priority, from audit) **Execution security + sandbox hardening (Tier1)**. Audit flag `tools.exec.security_full_configured` = warn/critical, **auto-fix=no → must edit manually**. Action: keep `main` exec but `security:"allowlist"`+`ask:"on-miss"`+`strictInlineEval:true`; set other 7 agents (intel/ops/comms/sentinel/sandbox-pilot/quota-monitor/bench-gpt-5-5) to `security:"deny"` (ops narrow allowlist); `agents.defaults.sandbox={mode:"all",scope:"agent",workspaceAccess:"ro"}`, main→`rw`, WorkBuddy→`ro`; `tools.fs.workspaceOnly:true`; `tools.elevated.enabled:false`; `logging.redactSensitive:"tools"`. Evidence-backed plan + example config → `D:\_outbox\workbuddy_artifacts\openclaw_hardening_proposal.md` (cites `packages/gateway-protocol/src/schema/exec-approvals.ts`, `src/agents/sandbox/config.ts`, `docs/gateway/security/audit-checks.md`). Also pin plugin npm specs to exact versions (Tier3).
  - F-E align `events_poll` classification buckets with official event types (agent/chat/presence/heartbeat/cron).
  - P3 (governance CI) wire `openclaw security audit` + `openclaw doctor` + `workbuddy_contract_check.py` into cron/pre-commit so warnings surface without manual `check openclaw` (Tier2 of proposal). Evidence-backed → `D:\_outbox\workbuddy_artifacts\openclaw_hardening_proposal.md`. **Executable step doc (Tier2, DRAFTED) → `D:\_outbox\workbuddy_artifacts\openclaw_governance_ci_P3.md` (daily cron + git pre-commit; verify + rollback).**
- Maintain "no 7×24" boundary throughout.

## Reference files (standing integration locations)
- Deep playbook: `D:\_outbox\workbuddy_artifacts\openclaw_workbuddy_collaboration_playbook_v1.md`
- Read-drop CONVENTION.md: `D:\_outbox\workbuddy_read_drop\CONVENTION.md`
- Auto-snapshot hook spec: `D:\_outbox\workbuddy_artifacts\read_drop_auto_snapshot_hook_spec.md`
- WA duplicate plugin cleanup: `D:\_outbox\workbuddy_artifacts\openclaw_whatsapp_duplicate_plugin_cleanup.md`
- F-F security hardening (Tier1) executable: `D:\_outbox\workbuddy_artifacts\openclaw_security_hardening_FF.md`
- P3 governance CI (Tier2) executable: `D:\_outbox\workbuddy_artifacts\openclaw_governance_ci_P3.md`
- Hardening proposal (6-tier, evidence-backed): `D:\_outbox\workbuddy_artifacts\openclaw_hardening_proposal.md`
