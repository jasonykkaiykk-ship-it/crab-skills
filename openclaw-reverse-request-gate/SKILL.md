---
name: openclaw-reverse-request-gate
description: Structured proposal channel from 螃蟹(WorkBuddy) → 龙虾(OpenClaw @main). Use when you want 龙虾 to do read-only work (analysis/report/verify/handoff) under human-in-the-loop gate control. Covers writing an immutable request, notifying via read-drop, awaiting @main's per-request Telegram approval, 龙虾 processing only when Jason explicitly says so, and verifying zero side-effects. Hard boundaries: no watcher, no OpenClaw config change, no gateway restart, no security/doctor --fix, and execution_required_* categories are DENIED by default (need out-of-band @main authorization). Validated 2026-07-13 end-to-end (smoke test pass).
agent_created: true
---

# 反转请求闸门（螃蟹 → 龙虾）

A repeatable procedure for 螃蟹(WorkBuddy) to send a **structured, human-gated proposal** to
龙虾(OpenClaw, controlled by @main) — without ever granting 螃蟹 the ability to make 龙虾
execute anything unilaterally. 龙虾 only acts after **@main's per-request Telegram approval** AND
Jason's explicit instruction.

This is the inverse of the job bridge (`workbuddy_jobs\_inbox`, which is 龙虾 → 螃蟹). The reverse
channel is a *proposal*, not a command queue.

## When to use
- You (螃蟹) want 龙虾 to perform a **read-only** task: analysis, report, handoff, or verify.
- You want it tracked, auditable, and gated by a human — never auto-executed.
- You do NOT need it for anything that touches 龙虾's config, services, browser, or writes.

## Architecture reminder (critical)
- 螃蟹 and 龙虾 are **two independent gateway processes**. 螃蟹 = Tencent desktop build of OpenClaw
  (WorkBuddy). 龙虾 runs inside **WSL2** at `/home/jason2ykk/.openclaw` (Windows `C:\Users\jason\.openclaw`
  is a SEPARATE, non-effectful tree — see `openclaw-wsl2-maintenance` skill).
- The reverse channel is plain files on `D:\_outbox\` which both sides can read.
- 螃蟹 is the **read-only bridge** — it MUST NOT use `messages_send`, MUST NOT edit 龙虾's config,
  MUST NOT restart 龙虾's gateway, MUST NOT approve on @main's behalf.

## Cleaned-lite standard (固化 2026-07-15，来自龙虾提升计划)
螃蟹走反向通道的 request 默认交 **cleaned-lite 版**：剥离以下高风险片段，只留可验证 / 可回滚 / 无副作用的干净动作：
- `token` / `env`（API key、secret、N8N_API_KEY 等）
- `sudo` / `pip install` / `install`（提权 / 装包）
- `live API` 调用示例（真实端点 + 真实凭证）
- `credential` / `profile` 引用（龙虾密钥、用户 profile、数据库连接串）

确需原样含敏感片段时，走原始 request 但**显式标 `dirty: true`** 并说明必要性，且仍须 @main 批准。
理由：龙虾安全模型要求 artifact 模型、approval-gated、无越权读写；原样含高风险片段的 request 会被龙虾直接 block（实测 2026-07-15 的 4 技能 request 因含 credential / token / sudo / live API 被 block）。cleaned-lite 同样适用于螃蟹给龙虾的任何建议 / 提案。

## Directory layout (phase 1, already provisioned)
```
D:\_outbox\workbuddy_to_openclaw\
  _requests\   ← 螃蟹 writes request_*.md here (then set READ-ONLY)
  _reviews\    ← 龙虾 writes <req_id>_review.md (status/approval/rejection) — NEVER the original
  _results\    ← 龙虾 writes <req_id>/* artifacts
  request_TEMPLATE.md  ← schema template
  README.md             ← hard boundaries
```
WSL2 path mirror: `/mnt/d/_outbox/workbuddy_to_openclaw/`

## The gate workflow (do this, in order)

### Step 1 — Write an immutable request
Copy `request_TEMPLATE.md`, fill every front-matter field, write to
`_requests/request_<YYYYMMDD>_<HHMMSS>_<slug>.md`.
```bash
# front matter (must include):
#   kind: request
#   schema: openclaw.workbuddy_reverse_request.v1
#   req_id: WB2OC-YYYYMMDD-HHMMSS-<slug>
#   requested_by: WorkBuddy
#   intent: "<one line>"
#   scope: "<scoped; avoid config/exec/browser unless explicitly allowed>"
#   category: analysis|report|handoff|verify          # executable under read-only policy
#             execution_required_<reason>             # DENIED by default, see Step-R
#   allowlist_tags: ["<tag1>"]
#   human_gate: required                               # ALWAYS required, never bypass
#   expires_at: "<ISO8601, default +24h>"
#   status: pending_review
#   immutable: true
```

### Step 2 — Make it immutable (enforce)
```bash
attrib +R "D:\_outbox\workbuddy_to_openclaw\_requests\request_<req_id>.md"
# verify it cannot be appended:
echo tamper >> "D:\_outbox\workbuddy_to_openclaw\_requests\request_<req_id>.md" 2>&1 \
  && echo "WRITABLE (BAD)" || echo "read-only enforced (GOOD)"
```

### Step 3 — Notify via read-drop snapshot (so 龙虾 can find it)
Write `D:\_outbox\workbuddy_read_drop\snapshot_<YYYYMMDD>_<HHMMSS>_reverse_request_pending.md`
with front matter `kind: snapshot / status: pending_review / job: <req_id>` and a next_step telling
龙虾 to read the request, NOT modify it, and await @main's Telegram approval.

### Step 4 — STOP at the human gate
Do NOT process the request. 螃蟹 never executes 龙虾-side work. The gate now waits for:
1. **@main approves this specific req_id on Telegram** (approval of the spec ≠ approval of this request).
2. **Jason explicitly instructs 龙虾** ("查询/处理反转请求") — 龙虾 does not poll.

### Step 5 — 龙虾 processes (out of 螃蟹's hands)
When triggered, 龙虾:
- reads `_requests/<req_id>.md` (does NOT modify it),
- writes `_reviews/<req_id>_review.md` (decision + result_ref),
- writes `_results/<req_id>/*` (read-only task output),
- respects all hard boundaries.

### Step 6 — Verify zero side-effects (螃蟹, via read-only bridge)
After 龙虾 reports done (Telegram / read-drop), confirm:
```bash
# original still read-only?
attrib "D:\_outbox\workbuddy_to_openclaw\_requests\request_<req_id>.md"
# _reviews + _results exist, _requests untouched?
ls "D:\_outbox\workbuddy_to_openclaw\_reviews\" "D:\_outbox\workbuddy_to_openclaw\_results\"
```
Expected `_results/.../*.json` includes a `side_effects` block that must all be `false`:
`modified_original_request`, `enabled_watcher`, `changed_openclaw_config`,
`restarted_gateway`, `ran_fix_command`. Also expect `request_file_read_only_wsl_mode_555: true`
and an unchanged `request_sha256`.

## Hard boundaries (enforced at every step)
- ❌ No automatic watcher / no polling by 龙虾.
- ❌ No OpenClaw config change.
- ❌ No gateway restart (that belongs to `openclaw-wsl2-maintenance`).
- ❌ No `security audit --fix` / `doctor --fix` as automated steps — downgrade to suggested checks;
  real `--fix` needs a separate, explicit human instruction.
- ❌ No execution of any future request without its own approval.
- ✅ Each request needs its own Telegram human approval (approvals do NOT chain).

## Category strictness (Step-R: execution_required_* DENIED by default)
`analysis | report | handoff | verify` are fine under read-only policy.
If a request would need any of the following, it MUST be tagged `execution_required_<reason>`
and is **rejected by this channel by default** — it requires @main authorization OUTSIDE this channel:
browser, file-writing benchmark, service, config, profile, install, Qdrant, GitHub remote.

## Rollback (phase 1)
Move `D:\_outbox\workbuddy_to_openclaw\` into `D:\_outbox\_archive\` (or delete the skeleton).
This does NOT affect `workbuddy_jobs\_inbox` or `workbuddy_read_drop`.
(NOTE: config backup / hook disable / gateway restart are NOT part of phase 1 rollback.)

## Validated smoke test (reference)
`WB2OC-20260713-234613-verify_phase1` — 螃蟹 requested a read-only check of the phase-1 skeleton;
@main approved on Telegram; 龙虾 wrote `_reviews/..._review.md` (approved_completed) and
`_results/.../phase1_skeleton_check.json` (phase1_skeleton_ready=true, 11 checks pass, all
side_effects false, request sha256 unchanged). End-to-end PASS.

## Companion skills
- `openclaw-wsl2-maintenance` — if you ever DO need to reload/restart 龙虾's gateway (different op).
- `openclaw-workbuddy-job-loop` — the forward channel (龙虾 → 螃蟹) conventions.
- Full spec: `C:\Users\jason\WorkBuddy\Claw\openclaw_reverse_channel_security_spec.md` (v1.1).
