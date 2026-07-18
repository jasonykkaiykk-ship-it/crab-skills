---
name: agent-capability-benchmark
description: "Benchmark, grade, and improve an autonomous agent's capability on a specific surface (e.g. Windows desktop automation, browser automation, file/command ops). This skill should be used when the user wants to (1) measure an agent's level on a capability, (2) find its weakest tasks, (3) propose concrete enhancements backed by reference benchmark methods (WindowsAgentArena, OSWorld, UFO, OmniParser, Agent-S, Cradle), and (4) re-test to confirm level uplift. Produces a graded test spec, a gap analysis, an enhancement proposal, and a tightened re-test spec. Works over an async reverse channel such as the OpenClaw to WorkBuddy read-drop, where the agent self-reports results as JSON."
agent_created: true
---

# Agent Capability Benchmark (测级 → 短板分析 → 提案 → 复测)

A reusable 4-phase loop for objectively measuring and raising an agent's
capability on a target surface, then proving the improvement with a re-test.

## When to use
- "Test OpenClaw's Windows automation level", "benchmark agent X on task Y",
  "measure how good the agent is at a capability", "improve the agent's
  capability on a surface".
- Any time the user wants a graded, evidence-based capability assessment rather
  than a vibe-based one.

## Core principle
Grade by **execution-based evidence**, not self-claim. Every task ends in a
verifiable artifact (a file, a process state, a DOM/UIA readback, a final URL)
that an independent verifier can check. This mirrors how real agent benchmarks
(WindowsAgentArena, OSWorld) are scored: Task Success Rate on observed state.

## Security baseline (risk posture) — 勿过紧
Do NOT let security hardening throttle capability, throughput, or latency.
Guiding posture (user-confirmed 2026-07-13):

- **Top priority is output quality + low speed delay.** Security is a means,
  not the goal.
- **Accept risks we can afford.** When a capability needs a permission / channel
  that carries *manageable* risk, prefer enabling it and labeling the risk, over
  blocking it.
- **Sandbox / isolation visibility gaps are acceptable residual risk** when the
  agent's *measured capability* is already proven (e.g. OWACT `mxc_sandbox:
  not_detected` but stable L5). Do not spin up a "close the gap" task that only
  adds process overhead without improving delivered output.
- Apply this when scoring robustness tasks (Phase 1 E) and when deciding whether
  a residual open item (Phase 4.4) is a blocker or just a note.

## Phase 1 — 测级 (Benchmark / Grade)
1. Pick the target surface and 4–6 capability dimensions (e.g. file, command,
   app-launch, screen-grounding, browser, robustness).
2. Author a test spec with N tasks, each carrying: id, instruction, expected
   artifact, points (usually 2), and a verifier rule. Use the template in
   `references/owact_template.md` as the starting skeleton.
3. Borrow method from `references/benchmark_methods.md`:
   - Task Success Rate as primary metric (WindowsAgentArena / OSWorld).
   - Execution-based eval: a verifier script checks final state.
   - Screen grounding via UIA tree or OmniParser (UFO / OmniParser).
   - Composite + robustness tasks (Agent-S / Cradle / WAA "hard").
4. Map score% to level: under 10% L0, 10-35% L1, 35-60% L2, 60-80% L3,
   80-95% L4, over 95% L5.
5. Deliver the spec to the agent over the reverse channel (see "Delivery").

## Phase 2 — 短板分析 (Gap analysis)
1. Read the agent's self-reported result JSON (schema `*.owact_result.v1[.1]`).
2. Identify **persistent** failure modes — tasks that failed/partial across
   multiple runs, not one-off flakes.
3. Cross-check against the agent's own `improvement_suggestions` (if present) —
   agreement is a strong signal the diagnosis is right.
4. Record: failing task id, symptom, and root cause (e.g. "no UIA tree",
   "no CDP end-state", "process-launch race").

## Phase 3 — 提案 (Enhancement proposal)
1. For each root cause, map a concrete technique from `references/benchmark_methods.md`:
   - No screen grounding → UIA control tree (UFO) + ValuePattern readback;
     OmniParser vision as fallback for non-UIA surfaces.
   - No browser end-state → attach CDP / Playwright, assert final URL + content.
   - Process-launch race → poll `MainWindowHandle != 0` before reporting.
   - Ambiguity/destruction → plan/confirm/quarantine policy.
2. Include a short, runnable prototype (PowerShell/Python) so the agent can
   adopt it directly — do not just describe.
3. **Stay within bounds**: emit a proposal + tightened re-test spec only. Do
   NOT modify the target agent's config or push to its live chat. The reverse
   channel is read-only/scan-based by design.

## Phase 4 — 复测 (Re-test to prove uplift)
1. Tighten the spec (call it v1.1): require the previously-partial tasks to
   meet the stricter bar (UIA bbox instead of bare coords; readback == expected;
   CDP final-URL assert). Keep everything else identical.
2. Deliver v1.1 + proposal + prototypes via the reverse channel.
3. Wait for the agent's v1.1 result JSON. Confirm level uplift AND that the
   targeted `uia`/capability flags flipped (e.g. `uia: false → true`).
4. Report the run trajectory (score per run) to show stability, not just a
   single lucky pass. Note any residual open item (e.g. sandbox visibility) as a
   non-blocking risk per the Security baseline — do not turn it into a follow-up
   task unless it actually degrades delivered output.

## Delivery over the reverse channel (OpenClaw to WorkBuddy example)
- **Forward (WorkBuddy → agent)**: copy spec/proposal/prototypes into the
  agent's scan directory (e.g. `D:\_outbox\workbuddy_read_drop\`) and drop a
  `snapshot_YYYYMMDD_(topic).md` pointer. The agent self-fetches on scan, OR the
  user pastes the spec text into the agent's chat (Telegram/WhatsApp).
- **Back (agent → WorkBuddy)**: the agent writes
  `windows_automation_test_result_v1.1_(timestamp).json` to the same dir;
  WorkBuddy reads it.
- **Boundary**: WorkBuddy's OpenClaw connector is read-only (`openclaw-readonly`,
  7 inspect tools). There is NO send tool — never claim you "messaged" the
  agent. If a live push is needed, hand the user copy-paste text.
- Live state checks available: `conversations_list`, `permissions_list_open`,
  `events_poll` (counts only; bodies not exposed on read-only path).

## Outputs to produce
- `(surface)_automation_test.md` — v1 graded spec.
- `(surface)_automation_enhance.md` — enhancement proposal (P0/P1/P2…).
- `(surface)_automation_test_v1.1.md` — tightened re-test.
- `owact_enhancement_report.md` — closure report with run trajectory.
- Prototype scripts (e.g. `uia_probe.ps1`, `cdp_browser_probe.py`).

See `references/owact_template.md` for the task/spec skeleton and
`references/benchmark_methods.md` for the source-method mapping.
