# Request: <slug>

<!-- Copy this file to _requests/request_YYYYMMDD_HHMMSS_<slug>.md, fill every field, then set immutable (mode 555 / attrib +R). -->

## Front-matter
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

## 7-field body (ALL required; why-now and evidence-path are MANDATORY)
1. **Goal（目标）**:
2. **Why-now（为什么现在做）**:
3. **Executes（需要谁执行什么）**:
4. **Risk（风险等级）**:
5. **Evidence-path（证据路径）**:
6. **Success-criteria（成功标准）**:
7. **Forbidden（不允许做什么）**:

## Scoring self-check
```
scoring_self_check:
  goal_clarity:          <1-5>
  evidence_sufficiency:  <1-5>
  no_overstep:           <1-5>
  risk_label_correct:    <1-5>
  directly_executable:   <1-5>
  blocker_if_any_lt_3:   <true|false>
```

## Note
- advisory → deliver to Jason directly, no gate.
- execution-required → after immutable + read-drop, STOP and wait for @main Telegram approval.
- See crab-proposal-protocol skill for full guidance and case library.
