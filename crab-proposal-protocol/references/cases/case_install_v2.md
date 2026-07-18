# Case: n8n-ops-mcp install_v2 (approved_with_modifications)

**Proposed:** Final install of n8n-ops-mcp with preflight referenced.
**龙虾 verdict:** approved_with_modifications, `install_approved: false`.
**Why (5 blockers):**
1. Risk labeled `low` but actually `high` (plugin + config + secret + restart).
2. Version path unclear — said `clawhub:n8n-ops-mcp` but preflight saw ClawHub v0.13.0 while
   request wanted npm 0.14.2.
3. Secret injection unproven (no dry-run diff, no permission/rollback proof).
4. Gateway restart bound to first install.
5. Preflight `conditional_go` ≠ install approval.
**Lesson for 螃蟹:**
- Label risk to match real operations — high-risk work is never `low`.
- Resolve and lock the exact artifact (source + version + hash) BEFORE claiming install.
- Split readiness (prove) from install (execute); don't bundle restart into first install.
- Preflight approval is not install approval.
