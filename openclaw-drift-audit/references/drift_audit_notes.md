# Drift Audit — Worked Notes & Lessons

## Worked example (2026-07-16)

Unified audit across CC Switch + Codex + Quota produced this result:

| Subsystem | config-state | actual-state (Windows ns) | drift | severity |
|---|---|---|---|---|
| CC Switch | enableLocalProxy=true | 127.0.0.1:15721 LISTENING=True | **No** | - |
| Codex | base_url=127.0.0.1:15721/v1 (DeepSeek) | upstream proxy listening → reachable | **No** | - |
| Quota | probe stopped 07-10 → all stale → eligible 0/10 | reset passed → eligible 10/10 | **Yes** | P1 |

**Real drift = 1 / 3.** Only Quota is a genuine, namespace-independent discrepancy.

## The false-negative that motivated this skill

Initial read of `cc_switch_status.py` (run in WSL2) showed `listening=false` for all
proxy ports and warnings like "DB marks proxy enabled but port is closed". This looked
like CC Switch proxy was dead → Codex(DeepSeek) unreachable.

Correction via claim-vs-verified:
- WSL2 `socket.connect('127.0.0.1',15721)` → exit 111 (refused) — WSL namespace.
- Windows-native `Test-NetConnection 127.0.0.1 15721` → **True** — Windows namespace.
- Conclusion: the proxy was UP the whole time. The "down" report was a WSL/Windows
  localhost namespace artifact, not a real fault.

Lesson: **never trust a WSL-side localhost port check for a Windows-side service.**
Always re-verify in the Windows namespace before declaring a subsystem broken.

## Environment facts confirmed

- Codex client is repointed to **DeepSeek** (`model=deepseek-v4-flash`,
  `base_url=http://127.0.0.1:15721/v1` via CC Switch proxy). "Codex runs on DeepSeek"
  is accurate.
- Codex `active-workspace-roots = \\wsl.localhost\Ubuntu-22.04\` — same WSL2 where
  OpenClaw (龙虾) gateway runs.
- OpenClaw quota cache at `~/.openclaw/workspace/config/openclaw_profile_quota_cache.json`;
  staleness threshold `FRESH_QUOTA_MAX_AGE_SECONDS = 2h`; route guard excludes
  `freshness != {fresh, recent}`. Root cause of quota drift = staleness ignores
  reset_5h_at / reset_week_at expiry.

## Reusable scripts

- `scripts/unified_drift_audit.py` — the audit driver (read-only, self-contained).
- Reused: `~/.openclaw/workspace/tools/cc_switch_status.py` (龙虾),
  `reset_aware_probe.py` (螃蟹, in reverse-channel tools dir).
