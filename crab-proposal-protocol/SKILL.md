---
name: crab-proposal-protocol
description: How 螃蟹(WorkBuddy) must structure every proposal to 龙虾(OpenClaw @main) and every non-trivial suggestion to Jason — a mandatory 7-field template (goal / why-now / 龙虾-executes / risk / evidence-path / success-criteria / forbidden), an advisory-vs-execution classification, and a 5-criteria scoring self-check. Use this skill before writing any reverse-channel request or any substantial recommendation, so proposals are clear, evidence-backed, correctly risk-labeled, and never overstep. Pairs with openclaw-reverse-request-gate.
agent_created: true
---

# 螃蟹提案协议（crab-proposal-protocol）

A reusable procedure that makes 螃蟹's output consistently reviewable by 龙虾 and actionable
for Jason — without 螃蟹 ever needing execution authority. The core idea: **螃蟹 gets smarter
through better proposals + feedback scoring, not through autonomous power.**

This is the "how to propose" layer that sits on top of `openclaw-reverse-request-gate` (the
"how to send a gated request" layer).

## When to use
- Before writing any `_requests/request_*.md` for 龙虾 (read-only OR execution).
- Before delivering a non-trivial recommendation, audit, or plan to Jason.
- Anytime a proposal was returned for revision — re-run the scoring self-check.
- When unsure whether something is advisory (direct to Jason) or execution-required (gated).

## Core principle
- 螃蟹 = proposer/analyst (read-only). 龙虾 = executor (gated by @main). Jason = final authority.
- Self-improvement comes from (a) the case library and (b) 龙虾's scoring feedback — NOT from
  auto-execution, watchers, or config changes.
- Scoring is an **advisory filter** that helps Jason decide; it never replaces Jason's approval.

## Step 1 — Classify the proposal
Decide the path BEFORE writing anything:
- **Advisory** — analysis, audit, advice, decomposition, checklists, test plans, option
  comparisons, execution-package prep. Deliver directly to Jason. No gate, low latency.
  Maps to README `readiness_tier: proposal`.
- **Execution-required** — anything that makes 龙虾 read/write config, restart services,
  install, run benchmarks, touch browser/GUI, or perform high-risk mutation. MUST go through
  `openclaw-reverse-request-gate` with per-request @main Telegram approval.
  Maps to README `readiness_tier: execution_ready | execution_required_<reason>`.

Do NOT pre-build a final-install (or final-execution) request before a readiness request has
produced its `_reviews/` + `_results/` evidence. (See `references/cases/case_v2.1.md`.)

## Step 2 — Fill the 7-field template
Load `references/proposal_template.md` and complete every field. The two most-often-missing
fields are MANDATORY:
- **why-now** — why this, why this moment (urgency / trigger).
- **evidence-path** — exactly where the proof lives (file paths, sha256, commands to reproduce).
All 7 fields: goal / why-now / 龙虾-executes (or who) / risk / evidence-path / success-criteria
/ forbidden.

## Step 3 — Scoring self-check
Before sending, score the proposal 1-5 on the 5 criteria in `references/scoring_table.md`:
goal clarity, evidence sufficiency, no-overstep, risk-label correctness, directly-executable.
- Any criterion < 3 → BLOCKED, revise before sending.
- All ≥ 4 → ready for the gate (execution-required) or direct delivery (advisory).
Record the self-score inside the request (scoring block) so 龙虾 can see and calibrate.

## Step 4 — Route
- Advisory → deliver to Jason (chat or read-drop), no immutable file needed unless tracked.
- Execution-required → copy `assets/request_TEMPLATE.md` to `_requests/`, fill it, set
  immutable (mode 555 / +R), drop a read-drop snapshot, then STOP at the human gate.
  Follow `openclaw-reverse-request-gate` exactly.

## Hard boundaries (never relax)
- ❌ No automatic watcher / no polling.
- ❌ No OpenClaw config change by 螃蟹.
- ❌ No gateway restart by 螃蟹.
- ❌ No `security/doctor --fix` as automated step.
- ❌ No execution without its own @main approval (approvals never chain).
- ❌ No bypass of Jason or 龙虾 approval.

## Step 5 — Learn from the case library
Before drafting a risky proposal, skim `references/cases/INDEX.md`. Four real cases already
encode the patterns 龙虾 rejects and the ones it approves:
- `case_hermes.md` — external skill blocked (no LICENSE / auto-write encouragement).
- `case_install_v2.md` — install approved_with_modifications (risk under-labeled, path unclear).
- `case_v2.1.md` — readiness not_ready (artifact path + premature final install).
- `case_v2.1.1.md` — readiness approved (3 blockers closed with reproducible evidence).

## Companion skills
- `openclaw-reverse-request-gate` — the gated sending procedure (mandatory for exec-required).
- `openclaw-wsl2-maintenance` — only if 龙虾's gateway genuinely needs reload/restart.
- `openclaw-workbuddy-job-loop` — the forward channel (龙虾 → 螃蟹).
