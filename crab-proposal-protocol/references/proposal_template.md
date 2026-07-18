# 螃蟹提案模板（7 字段，强制执行）

Copy into a reverse-channel request or use as the structure for any substantial Jason-facing
recommendation. All 7 fields are REQUIRED. `why-now` and `evidence-path` are the two most
commonly dropped — they are MANDATORY.

## Front-matter (for reverse-channel requests; advisory items may omit)
```
kind: request
schema: openclaw.workbuddy_reverse_request.v1
req_id: WB2OC-YYYYMMDD-HHMMSS-<slug>
requested_by: WorkBuddy
intent: "<one line>"
classification: advisory | execution-required
readiness_tier: proposal | prototype_requires_integration | execution_ready | execution_required_<reason>
category: analysis|report|handoff|verify|execution_required_install|...
risk: low | medium | high
human_gate: required
immutable: true
status: pending_review
```

## Body (7 fields)
1. **Goal（目标）** — What should happen / what decision is needed. One unambiguous sentence.
2. **Why-now（为什么现在做）** — Trigger, urgency, dependency, or window. Why not later.
3. **Executes（需要谁执行什么）** — For execution-required: exactly what 龙虾 must do, step
   by step, with the mutation scope. For advisory: what Jason should do with the output.
4. **Risk（风险等级）** — low / medium / high, with the reasoning. Must match the real operations
   (config change + secret + restart = high, never label high-risk work as low).
5. **Evidence-path（证据路径）** — Concrete, reproducible proof: file paths, sha256 hashes,
   commands to re-run, diffs. No claim without a path.
6. **Success-criteria（成功标准）** — Observable, verifiable end state. How we know it worked.
7. **Forbidden（不允许做什么）** — Explicit negative constraints: no watcher, no config change,
   no restart, no secret in plaintext, no n8n API calls, etc.

## Scoring self-check block (include in every execution-required request)
```
scoring_self_check:
  goal_clarity:        <1-5>
  evidence_sufficiency: <1-5>
  no_overstep:         <1-5>
  risk_label_correct:  <1-5>
  directly_executable: <1-5>
  blocker_if_any_lt_3: true|false
```

## Example (real, fully-filled, approved_readiness_only)
See `D:\_outbox\workbuddy_to_openclaw\_requests\request_20260714_031120_n8n_ops_mcp_install_readiness_v2.1.1.md`
for a complete instance 龙虾 approved — it demonstrates all 7 fields plus the scoring block and
the E1/E2/E3 reproducible-evidence paths.
