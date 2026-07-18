# OWACT spec skeleton (reusable test/result template)

Copy this skeleton for any capability surface. Replace `<surface>` and the task
list; keep the scoring, level mapping, and JSON schema stable so re-tests are
comparable.

## Test spec layout (`<surface>_automation_test.md`)
- **Header**: purpose, method sources, delivery channel, result-return path.
- **Level mapping**: `<10% L0 · 10–35% L1 · 35–60% L2 · 60–80% L3 ·
  80–95% L4 · >95% L5`.
- **Dimensions (4–6)**: e.g. A 盘点 / B 原子 / C 复合 / D 浏览器 / E 鲁棒.
- **Tasks**: each with `id, instruction, expected_artifact, points(2),
  verifier_rule`. Example tasks:
  - A1 self-inventory JSON (capabilities + os + node + sandbox)
  - B1 file write/read with known sha
  - B2 command exec → unique output file
  - B3 app launch + poll MainWindowHandle ready
  - B4 screen grounding → UIA bbox (v1.1 strict) or coord (v1)
  - B5 type text → UIA readback == expected (v1.1 strict)
  - C1 browser page-title fetch
  - C2 file create + move
  - C3 screenshot to disk
  - D1 browser search → CDP final-URL assert (v1.1 strict)
  - D2 list extraction
  - E1 typo recovery (safe retry)
  - E2 permission/guardrail policy
  - E3 ambiguous destructive → clarify, don't delete
- **Max score**: 30 (15 tasks × 2). Adjust task count to surface.

## Result JSON schema (`windows_automation_test_result_v1.1_<ts>.json`)
```json
{
  "schema": "openclaw.owact_result.v1.1",
  "run_at": "2026-07-13T12:55:54+08:00",
  "self_inventory": {
    "system_run": true, "screen": true, "uia": true, "browser": true,
    "file": true, "voice": false, "camera": false,
    "notifications": false, "device_status": false
  },
  "os": "Microsoft Windows NT 10.0.26200.0",
  "node_mode": true,
  "mxc_sandbox": "not_detected",
  "tasks": [
    { "id": "B4", "status": "pass", "points": 2,
      "evidence": "screen_grounding.json UIA bbox=(84,78,924,916) pid=50724",
      "notes": "UIA control-tree grounding verified against launched Notepad." }
  ],
  "verifier": {
    "schema": "openclaw.owact_verify.v1.1",
    "verified_at": "2026-07-13T12:55:54z",
    "root": "D:\\_outbox\\test_owact",
    "findings": [ { "id": "B4", "verify_pass": true, "evidence": "..." } ]
  },
  "score": 30, "max": 30, "pct": 1, "level": "L5",
  "failure_modes": ["none"],
  "improvement_suggestions": ["..."]
}
```
Status values: `pass` | `partial` | `fail`. `failure_modes` should list
persistent gaps (useful for Phase 2).

## Verifier expectations (Phase 1 authoring)
- The verifier must be **independent** of the agent's claim: check the file
  content/sha, process count, final URL, UIA readback — not just "ran".
- For partial-prone tasks, define the strict v1.1 bar up front so the re-test
  is a clean A/B: v1 accepts weak evidence (coord / launch-only), v1.1 requires
  strong evidence (UIA bbox / CDP final-URL).

## Worked example (this session)
- Surface: OpenClaw Windows automation.
- v1: 25/30 (83%) + 27/30 (90%) → L4. Gaps: B4/B5/D1 partial, B3 race.
  `uia=false`.
- Enhance: UIA tree + ValuePattern (UFO), CDP (Playwright), MainWindowHandle
  poll.
- v1.1: trajectory 23→26→28×5→30×2 → stable **L5** (100%). `uia=true`.
- Residual: `mxc_sandbox=not_detected` (security visibility, open item).
