# Case: n8n readiness v2.1 (not_ready)

**Proposed:** install_readiness request claiming 3 blockers closed.
**龙虾 verdict:** `not_ready`, 3 blockers.
**Why:**
1. `artifact_path_unproven` — `openclaw plugins install` has no `--dry-run`; ClawHub still
   showed `community v0.13.0`, so hash gate couldn't prove which artifact would load.
2. `secret_injection_unproven` — `.env` didn't exist; no proof gateway loads env without
   printing the key.
3. `premature_final_install` — a final-install request (v2.2) was built before v2.1 produced
   any `_reviews/`/`_results/` evidence.
**Lesson for 螃蟹:**
- Prove the artifact path with a pre-install hash check against the EXACT source 龙虾 will use.
- Do NOT pre-build a final-execution request before the readiness request yields evidence.
- Readiness evidence (readiness_report.md + install_plan.json) must exist before any final.
