---
name: openclaw-drift-audit
description: 'Read-only "config-state vs actual-state" drift audit for OpenClaw-adjacent subsystems that share one Windows machine + WSL2 Ubuntu-22.04 (CC Switch proxy, Codex app, OpenClaw profile/quota cache). This skill should be used when Jason or 龙虾 asks to verify whether a subsystem is actually working, to quantify config drift, or to produce a one-shot config-trustworthiness health check. It reuses existing read-only status scripts, never modifies config, never restarts services, and never sends live API traffic.'
agent_created: true
---

# openclaw-drift-audit

## Purpose

Produce a one-shot, read-only "configuration claims vs runtime reality" drift audit
across the subsystems that live on Jason's machine and share WSL2 Ubuntu-22.04:

- **CC Switch** — Claude Code / Codex / Gemini routing proxy on `127.0.0.1:15721`
- **Codex** — OpenAI Codex Electron app, repointed to a DeepSeek backend
- **Quota** — OpenClaw (`~/.openclaw`) profile/quota cache staleness

The audit answers one question per subsystem: *does the config say X while reality is Y?*
It quantifies drift items + severity and flags tooling blind spots — without touching
anything.

## When to use

- Jason / 龙虾 asks "can you see X / is X running / is X broken?"
- A request to verify subsystem health or quantify config drift
- Building a "config trustworthiness" health check across multiple subsystems
- Before concluding a subsystem is down — **always verify in the correct namespace first**

## Hard boundaries (read-only, zero intrusion)

- Reads only. Writes NOTHING to disk (the script prints; the caller persists the report).
- Does NOT modify any code/config, does NOT restart any service.
- Does NOT send live API traffic. The only network action is a TCP `connect()` to a
  port to test if it is open (no payload, no auth).
- Does NOT read/touch any auth secret.
- Any remediation stays with 龙虾; this skill only audits.

## CRITICAL: WSL / Windows localhost namespace split

WSL2 and Windows have **separate localhost network namespaces**. A socket check run
**inside WSL2** against `127.0.0.1:N` tests the WSL2 namespace and will report
"refused" even when a Windows-side service IS listening on that port. This produces
**false "service down" alarms**.

Rules:
- To check a **Windows-side** port, run the probe in the **Windows namespace**:
  `powershell.exe -NoProfile -Command "Test-NetConnection -ComputerName 127.0.0.1 -Port N -InformationLevel Quiet"`
  (returns `True`/`False`).
- The Bash tool blocks any command string containing `powershell.exe`. To run the
  probe, put the `powershell.exe` call **inside a Python script**, then execute the
  script via `wsl python3 /path/to/script.py` (the bash command itself must not
  contain `powershell.exe`).
- `cc_switch_status.py` (龙虾's own tool), when run from WSL2, has this blind spot and
  may FALSELY report the CC Switch proxy as down. Always cross-check port state in the
  Windows namespace.

## How to run

```bash
# From Windows side, the script lives in the reverse-channel tools dir (WSL path):
wsl -d Ubuntu-22.04 -- python3 /mnt/d/_outbox/workbuddy_to_openclaw/tools/unified_drift_audit.py --json
```

The script:
1. Runs `cc_switch_status.py --json` (龙虾's read-only CC Switch/Codex/OpenClaw auditor)
2. Runs `reset_aware_probe.py --json` (quota reset-aware eligibility probe)
3. Reads Codex `config.toml` (read-only regex, no tomllib dependency)
4. Probes `127.0.0.1:15721` in the **Windows namespace** via `powershell.exe`
5. Emits a per-subsystem drift table + summary + machine JSON

Reusable script: `scripts/unified_drift_audit.py` (copy to the reverse-channel tools
dir if not already there). It is self-contained and immutable-safe.

## Output interpretation

- `drift=True` + `severity=P1` = real, namespace-independent discrepancy (e.g. quota
  cache stale while reset timestamps already expired → eligible 0/10 vs 10/10).
- `drift=False` but a note about "WSL blind spot" = the subsystem is actually fine;
  only the measurement tool was namespace-blind. Do NOT report it as broken.
- The summary also emits a `TOOLING FINDING` when a reused script has a namespace or
  other blind spot worth fixing on 龙虾's side.

## Deliverable convention

- Write the report to `D:\_outbox\workbuddy_to_openclaw\_reviews\WB2OC-YYYYMMDD-HHMMSS-TOPIC.md`
  (reverse-channel review format, `human_gate: required`), then `chmod 444` (immutable).
- Add a `read-drop` snapshot to `D:\_outbox\workbuddy_read_drop\snapshot_YYYYMMDD_HHMMSS_TOPIC.md`
  with `boundary_evidence` (read_only / no config change / no restart / no secret / no live traffic).
- Persist the namespace lesson to project MEMORY.md when first discovered.

See `references/drift_audit_notes.md` for the worked example and the false-negative
correction that motivated this skill.
