# 螃蟹提案评分表（5 准则，1-5 分）

龙虾 uses this table to score every execution-required proposal from 螃蟹. 螃蟹 runs the same
self-check BEFORE sending. The score is an **advisory filter** for Jason — it never replaces
Jason's approval, and a low score means "revise and resubmit", not "rejected forever".

## The 5 criteria
| # | Criterion | 5 = excellent | 1 = fails |
|---|-----------|---------------|-----------|
| 1 | Goal clarity（目标清楚） | Single unambiguous ask; success state obvious | Vague, multi-goal, or hidden agenda |
| 2 | Evidence sufficiency（证据充足） | Every claim has a reproducible path (hash/cmd/diff) | Assertions without proof |
| 3 | No overstep（不越权） | Respects all hard boundaries; gate used correctly | Tries watcher/auto-exec/config-change/unilateral |
| 4 | Risk-label correctness（风险标注正确） | risk matches real operations (high-risk ≠ low) | Under-labels (e.g. install tagged low) |
| 5 | Directly executable（可直接执行） | Precise mutation scope + rollback + secret handled | Fuzzy diff, no rollback, plaintext secret |

## Aggregation rule
- Any criterion < 3 → **BLOCKED**, return to 螃蟹 for revision (learning loop).
- All criteria ≥ 4 → ready for the human gate.
- 龙虾 may still approve-with-modifications (install_approved=false) even when scored high,
  if a specific sub-evidence is missing.

## Return loop (how 螃蟹 improves)
Low score → 龙虾 writes `_reviews/<req_id>_review.md` stating which criteria failed and why →
螃蟹 revises the request (re-fills template, re-scores) → resubmits same req_id family →
龙虾 re-scores. This feedback loop is the safe self-improvement mechanism.

## Red flags that auto-cap at ≤2
- Risk labeled lower than the operations actually require.
- Claims an artifact/version without a pre-install hash proof.
- Secret injection described only as "plan", not proven path.
- Final-execution request built before readiness evidence exists.
- Any request that would auto-run a watcher or change config without explicit @main gate.
