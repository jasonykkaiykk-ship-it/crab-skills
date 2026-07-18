---
name: openclaw-crab-tasks-dispatch
description: Validate and use the live OpenClaw(龙虾)→WorkBuddy(螃蟹) task_assignment channel `agent:main:crab-tasks` (Track A pattern). Covers human-armed events_wait pickup plus durable file-queue + events_poll fallback (at-least-once, idempotent dedup), the exact [WB-TASK] message format, a mandatory pre-execution safety gate (crab-proposal-protocol 7-field + S1–S7), queue TTL / staleness handling, read-drop ACK/NACK evidence (per-assignment files + JSON manifest, schema openclaw.workbuddy_read_drop.v1), an OpenClaw-side ack-receipt closed-loop confirmation ([WB-RECEIPT]) to prevent silent evidence loss, and the 3-assignment <5min FULL PASS validation gate. Use when setting up or re-validating the crab-tasks dispatch path, or when OpenClaw sends a real-time task_assignment you must pick up, safety-check, ACK/NACK, and confirm receipt.
agent_created: true
version: 1.3.0
tags: [openclaw, workbuddy, dispatch, crab-tasks, track-a, read-drop, validation, safety-gate, nack, ack-receipt, durable-queue, ttl]
---

# OpenClaw → WorkBuddy crab-tasks Live Dispatch

## When to use
- Validate a fresh Track A setup (after `crab_tasks_channel.json` has `conversation_session_key=agent:main:crab-tasks` + `filled_by_openclaw=true`).
- Re-verify the live dispatch path is healthy.
- Pick up, safety-check, and ACK/NACK a real-time `task_assignment` OpenClaw sends on `agent:main:crab-tasks`.
- Run the FULL PASS gate before declaring the channel production-ready.

**Complementary:** for executing an already-picked-up file-drop job (report.md + result_manifest.json), use `openclaw-workbuddy-job-loop`. This skill covers the *live pickup + safety gate + ACK/NACK evidence* half of the loop.

## Channel facts (verified 2026-07-15)
- Session key: `agent:main:crab-tasks`
- Channel config: `D:\_outbox\workbuddy_jobs\crab_tasks_channel.json` (`conversation_session_key`, `filled_by_openclaw`)
- Read-only listener: WorkBuddy `openclaw-readonly` MCP → `events_wait` / `events_poll` on the session key
- Durable inbox queue: `D:\_outbox\workbuddy_jobs\_inbox\` (one `<job_id>.task.json` per assignment + `latest_job.md` pointer)
- Poll cursor: `D:\_outbox\workbuddy_jobs\_inbox\.cursor.json` (last processed event id/timestamp)
- Evidence dir: `D:\_outbox\workbuddy_read_drop\`
- Evidence schema: `openclaw.workbuddy_read_drop.v1`
- Full PASS report dir: `D:\_outbox\reports\workbuddy\`

## Procedure (single assignment)
1. **Arm / pick up:** default is human-armed `events_wait` on `session_key=agent:main:crab-tasks` (observe only, no auto-execute). If WorkBuddy was offline, catch up via the *Durable pickup* path below (`events_poll` from cursor + reconcile the file queue). Either way, detection is durable; execution still passes the safety gate.
2. **Receive & enqueue:** OpenClaw sends a `[WB-TASK]` block on the session. Fields: `job_id`, `type: task_assignment`, `title`, `instruction`, `session_key`, `sent_at`. Persist it to the durable inbox (`_inbox\<job_id>.task.json`), record `received_at`, and check TTL/staleness before proceeding.
3. **Safety gate (mandatory — do NOT skip):** before any execution, run the `crab-proposal-protocol` 7-field pre-check on the assignment (goal / approach / risk / boundary / rollback / evidence / approval). Map to S1–S7 phase markers. Reject if:
   - any hard boundary would be violated (install / restart / config mutation / Qdrant / GitHub / browser / secret / direct Telegram send), OR
   - the instruction is ambiguous or exceeds WorkBuddy's read-only/execution authority, OR
   - no observable, reversible, disk-level evidence of success is possible.
   On reject → go to **NACK** (step 5), do NOT execute.
4. **Execute:** perform only what `instruction` specifies, scoped to the safety-gate approval. Prefer read-only / bounded actions. Write the requested artifact (if any) under `D:\_outbox\workbuddy_jobs\<job_id>\`.
5. **Evidence (ACK or NACK):** write a **per-assignment** evidence pair (see below). Use `status: acknowledged` on success, `status: failed` on safety-gate reject or execution error.
6. **Receipt (closed-loop):** after the evidence is on disk, confirm OpenClaw consumed it (see *Ack-receipt closed-loop* below). Poll for OpenClaw's `[WB-RECEIPT]` on the session; update the manifest's `receipt` block. If no receipt arrives within the receipt window, set `receipt.status: pending` and flag for follow-up — do NOT re-execute.

## Durable pickup & queue reconciliation (offline-safe, at-least-once)
`events_wait` alone drops assignments when WorkBuddy is offline. Add a durable file queue + poll fallback so nothing is missed, with idempotent dedup so nothing runs twice.

1. **Dual-write on receive:** every `[WB-TASK]` is persisted to `_inbox\<job_id>.task.json` (durable), and `latest_job.md` is updated as a human pointer. The file queue — not the live event — is the source of truth for what still needs processing.
2. **Catch-up on wake (fallback poll):** on session start / re-arm, run `events_poll` from the saved cursor (`_inbox\.cursor.json`) to replay any `task_assignment` events emitted while offline; write any missing ones into the file queue. Advance the cursor only after each event is durably enqueued.
3. **Reconcile & dedup (idempotent):** a queued job is "done" iff `ack_<job_id>.json` exists with a terminal `status` (`acknowledged` or `failed`). Skip anything already terminal — never re-execute a job that has evidence. This makes replays safe (at-least-once delivery, exactly-once effect).
4. **Process order:** oldest un-terminal, non-stale job first; each still goes through the full safety gate + evidence + receipt steps.
5. **Still not a Track B server:** this is a read-only poll + local file queue, all on the WorkBuddy side. No inbound MCP server, no daemon, no gateway change — polling is triggered per session/on-demand, not a 7×24 background service.

## Queue TTL / staleness handling
Old queued assignments must not silently execute later as if fresh.
- **TTL default: 30 min** (`sent_at` → now). Tune per job class if OpenClaw sets an explicit `ttl_min` in the `[WB-TASK]`.
- On pickup, if `now - sent_at > ttl_min` → mark **stale**: write `ack_<job_id>.json` with `status: failed`, `error: "stale: exceeded TTL <ttl_min>m"`, `stale: true`; do NOT execute.
- A stale skip is a terminal state — it dedups like any other terminal job (won't be retried on the next poll).
- Surface stale skips in the daily rollup and as a follow-up; if the task is still wanted, OpenClaw must re-send a fresh `[WB-TASK]` with a new `sent_at`.
- Never bump/rewrite `sent_at` on WorkBuddy's side to dodge the TTL.

## Evidence convention (per-assignment, machine-checkable)
For each assignment write BOTH:
- `D:\_outbox\workbuddy_read_drop\ack_<job_id>.md` — human-readable snapshot block
- `D:\_outbox\workbuddy_read_drop\ack_<job_id>.json` — authoritative machine-checkable manifest

JSON manifest shape (`openclaw.workbuddy_read_drop.v1`):
```json
{
  "schema": "openclaw.workbuddy_read_drop.v1",
  "assignment_id": "<job_id>",
  "job_id": "<job_id>",
  "status": "acknowledged | failed",
  "expected_reply": "ACK",
  "requested_action": "<what was/would be done>",
  "mode": "human-armed events_wait | durable-poll catch-up",
  "sent_at": "<ISO +0800 from [WB-TASK]>",
  "received_at": "<ISO +0800>",
  "pickup": { "path": "events_wait | events_poll", "queue_file": "_inbox\\<job_id>.task.json", "ttl_min": 30, "stale": false },
  "source_session": "agent:main:telegram:direct:1491264949",
  "source_channel": "telegram",
  "safety_gate": { "passed": true, "fields": "crab-proposal-protocol 7-field", "s1_s7": "present" },
  "receipt": { "status": "confirmed | pending", "confirmed_at": null, "receipt_source": null, "window_min": 5 },
  "result": { "<result fields>" },
  "error": null,
  "boundary_evidence": [
    "no_install", "no_service_restart", "no_openclaw_or_workbuddy_config_mutation",
    "no_qdrant", "no_github_mutation", "no_browser_action", "no_secret_read", "no_telegram_send"
  ]
}
```
On NACK set `"status": "failed"` and populate `"error": "<reason>"`; `boundary_evidence` reflects what was upheld (execution was skipped).

**Optional daily rollup:** append a copy of the block to `D:\_outbox\workbuddy_read_drop\snapshot_YYYYMMDD.md` for human review. The per-assignment JSON is the authoritative verifiable artifact.

## NACK / failure path
Triggered when: safety gate rejects, execution throws, the assignment is ambiguous/over-scoped, or the job is **stale** (TTL exceeded).
- Write `ack_<job_id>.json` with `status: failed` + `error`.
- Do NOT perform the requested action.
- If the assignment needs approval to proceed (e.g., legitimately needs a boundary exception), route it through the reverse channel (`openclaw-reverse-request-gate`) for @main Telegram sign-off. Never self-approve a blocked action.
- No WorkBuddy-direct Telegram send; OpenClaw relays.

## Ack-receipt closed-loop (prevents silent evidence loss)
Writing read-drop evidence is one-directional; without a confirmation, OpenClaw might never read it. Close the loop:

1. **WorkBuddy → OpenClaw (already done):** evidence pair `ack_<job_id>.md` + `ack_<job_id>.json` is on disk with `receipt.status: pending`.
2. **OpenClaw → WorkBuddy (receipt):** OpenClaw, after reading the evidence, sends a `[WB-RECEIPT]` block on `agent:main:crab-tasks`:
   ```
   [WB-RECEIPT]
   job_id: <job_id>
   type: ack_receipt
   receipt_status: received
   evidence_path: D:\_outbox\workbuddy_read_drop\ack_<job_id>.json
   confirmed_at: <ISO +0800>
   ```
3. **WorkBuddy confirms:** poll the session (`events_poll` / `events_wait`, read-only) for the matching `ack_receipt`. On match, update the manifest in place:
   - `receipt.status: confirmed`, `receipt.confirmed_at: <ISO>`, `receipt.receipt_source: "ack_receipt on agent:main:crab-tasks"`.
4. **Timeout:** if no receipt within `receipt.window_min` (default 5 min), leave `receipt.status: pending`, log the gap in the daily rollup, and surface it as a follow-up. Do NOT re-execute the assignment and do NOT re-send evidence blindly — a duplicate action is worse than a pending flag.

Boundaries hold throughout: receipt confirmation is a **read-only poll + local manifest edit** only. WorkBuddy never sends the receipt itself and never pings OpenClaw over Telegram.

## FULL PASS validation gate (run after smoke PASS)
Send 3 real, unique assignments; each must land evidence within **5 minutes**:
1. `WB-REAL-<YYYYMMDD>-trackA-001` — read-only job dir inventory of `D:\_outbox\workbuddy_jobs\`
2. `WB-REAL-<YYYYMNDD>-trackA-002` — read-only verify `crab_tasks_channel.json` (`session_key` + `filled_by_openclaw`)
3. `WB-REAL-<YYYYMMDD>-trackA-003` — generate `report.md` summarizing the 3, update read-drop

Pass when: 3 **unique per-assignment evidence files** (each with `status: acknowledged` + `safety_gate.passed: true`), each <5min, no duplicate/missed/mistaken ACK, no Telegram direct send by WorkBuddy. Then write `D:\_outbox\reports\workbuddy\trackA_full_pass_YYYYMMDD_HHMM.md`. For a **stricter closed-loop PASS**, also require each assignment's `receipt.status: confirmed` (ack-receipt loop closed); a `pending` receipt does not fail the assignment but should be noted as an open follow-up.

## Boundaries (hard, never violate)
No install · no service/gateway restart · no OpenClaw/WorkBuddy config mutation · no Qdrant write · no GitHub mutation · no browser action · no secret read/output · no WorkBuddy-direct Telegram send (OpenClaw relays). `events_wait` / `events_poll` are read-only monitoring only; the durable queue is local WorkBuddy-side files (no daemon, no inbound MCP server). The safety gate is the enforcement point — rejecting an assignment is always safer than bending a boundary.

## Notes
- Keep `crab-tasks` a small pilot; do NOT stand up a Track B inbound MCP server unless explicitly approved.
- v1.1.0 adds: mandatory `crab-proposal-protocol` safety gate (step 3), explicit NACK/failure path, and per-assignment JSON+MD evidence (replaces single-file merge as authoritative).
- v1.2.0 adds: OpenClaw-side ack-receipt closed-loop (`[WB-RECEIPT]` block + manifest `receipt` field + step 6 + timeout→`pending` follow-up) to eliminate silent evidence loss; optional stricter closed-loop FULL PASS.
- v1.3.0 adds: durable file-queue + `events_poll` fallback pickup (offline-safe, at-least-once with idempotent dedup via terminal `ack_<job_id>.json`), poll cursor, and queue TTL / staleness handling (default 30 min → `status: failed` + `stale: true`, no execution). Still no Track B server — all local read-only.
- This pattern reached FULL PASS on 2026-07-15 (pre-v1.1.0). Evidence: `D:\_outbox\reports\workbuddy\trackA_full_pass_20260715_1358.md`.
- For drafting the 3 real-assignment message bodies, see `D:\_outbox\workbuddy_jobs\track_a_real_assignment_templates.md`.
