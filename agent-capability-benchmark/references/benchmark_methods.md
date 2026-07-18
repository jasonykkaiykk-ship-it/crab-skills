# Reference benchmark methods (what to borrow, and from where)

Use these published agent-benchmark repos to ground the test design and the
enhancement proposal. Do not reinvent scoring or grounding — reuse theirs.

## 1. microsoft/WindowsAgentArena (WAA)
- **What**: 154 Windows tasks, Task Success Rate as primary metric, execution-
  based evaluation (an eval script checks final environment state, not the
  agent's self-report).
- **Borrow**: Task Success Rate scoring; the idea that a verifier independently
  confirms state; "hard" task variants for robustness testing.
- **URL**: https://github.com/microsoft/WindowsAgentArena

## 2. xlang-ai/OSWorld
- **What**: 369 cross-platform tasks (43 Windows) with custom evaluation scripts
  per task; measures agent on real desktop apps.
- **Borrow**: per-task eval scripts (file/process/DOM state checks); the
  composite multi-step task pattern; human baseline (~72%) as a calibration
  reference for what "good" looks like.
- **URL**: https://github.com/xlang-ai/OSWorld

## 3. microsoft/UFO
- **What**: Windows GUI agent using a hybrid control model — UIAccess /
  UIAutomation control tree + Win32 + COM, plus a vision fallback.
- **Borrow (for screen grounding / readback)**:
  - Enumerate `AutomationElement` tree to get deterministic bounding boxes +
    control names (no OCR needed).
  - Use `ValuePattern` / `TextPattern` to *read back* typed/displayed text —
    this is what turns "typed something" into a verified pass.
  - Win32/COM for cases UIA cannot reach.
- **URL**: https://github.com/microsoft/UFO

## 4. microsoft/OmniParser
- **What**: screen parser that detects interactive regions, outputs bboxes +
  labels + OCR text (PaddleOCR/EasyOCR); often paired with a VLM for action.
- **Borrow (fallback grounding)**: when the target surface has no UIA tree
  (canvas, web content, games), use OmniParser vision grounding instead of bare
  coordinates. Recommended as a hybrid: UIA first, OmniParser fallback.
- **URL**: https://github.com/microsoft/OmniParser

## 5. simular-ai/Agent-S / BAAI/Cradle
- **Borrow**: hierarchical planning (high-level plan → fine-grained actions);
  knowledge/memory retention across runs; complex multi-app composite flows.
- **URLs**: https://github.com/simular-ai/Agent-S  ·  https://github.com/baai-agents/Cradle

## 6. Playwright / Chrome DevTools Protocol (CDP)
- **Borrow (browser end-state)**: launch the browser with
  `--remote-debugging-port=9222`, attach via CDP/Playwright, then
  `wait_for_url` + read final URL + extracted DOM content. This converts
  "opened a URL" into a verified final-state pass.
- **URLs**: https://playwright.dev  ·  https://chromedevtools.github.io/devtools-protocol/

## Scoring / level mapping (reuse verbatim)
- Score each task pass=2 / partial=1 / fail=0. Sum → pct of max.
- Level: `<10% L0 · 10–35% L1 · 35–60% L2 · 60–80% L3 · 80–95% L4 · >95% L5`.
- Calibration baselines (from WAA/OSWorld papers): human ~72–75%,
  strongest public agent ~12–20%. So L4+ already beats most public agents;
  L5 (>95%) is near-human on the covered tasks.

## Diagnosis → technique quick map
| Symptom (failure mode)            | Root cause            | Technique to propose            |
|-----------------------------------|-----------------------|----------------------------------|
| Screen action hits wrong/no target| No reliable grounding | UFO UIA tree + OmniParser fallback|
| Typed text unverifiable           | No readback           | UFO ValuePattern/TextPattern     |
| Browser task "launched only"     | No end-state check    | Playwright/CDP final-URL assert  |
| App launch flaky / not observed  | Process-launch race   | Poll MainWindowHandle != 0       |
| Destructive on ambiguous request | No guardrail          | Plan/confirm/quarantine policy   |
