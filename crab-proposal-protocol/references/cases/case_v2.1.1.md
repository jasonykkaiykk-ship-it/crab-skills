# Case: n8n readiness v2.1.1 (approved_readiness_only)

**Proposed:** Revised readiness with reproducible evidence closing all 3 blockers.
**龙虾 verdict:** `approved_readiness_only`, `install_approved: false`,
`readiness_status: ready_for_fresh_final_install_request`.
**Why it passed:**
- E1: `npm pack n8n-ops-mcp@0.14.2` tarball sha512 **matched** the pinned hash → install from
  npm directly (bypassing ClawHub v0.13.0), closing the artifact-path + version-drift blocker.
- E2: extracted `openclaw.plugin.json` + `src/config.ts` proved secret is read from
  `process.env[apiKeyEnv]` (default N8N_API_KEY); key source = 龙虾's own `db:user_api_keys`
  (in-memory, never plaintext in openclaw.json or logs).
- E3: live baseline unchanged; request file mode 555 immutable; contract self-test pass.
**Lesson for 螃蟹:**
- Close blockers with REPRODUCIBLE evidence (download + hash, extract + schema read), not prose.
- Readiness approval ≠ install approval — a fresh final-install request is still required and
  still gated.
- Respect the "no premature final" rule: v2.2 stayed parked until readiness passed.
