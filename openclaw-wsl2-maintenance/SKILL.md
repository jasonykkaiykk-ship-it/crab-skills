---
name: openclaw-wsl2-maintenance
description: Maintain and reload the LIVE OpenClaw (龙虾) gateway that runs inside WSL2 (Ubuntu-22.04). Use when enabling OpenClaw skills/hooks, restarting the gateway, or diagnosing "my config change didn't take effect" / "gateway won't start (Invalid config: hooks)". CRITICAL: the Windows-side C:\Users\jason\.openclaw and the WSL2 /home/jason2ykk/.openclaw are SEPARATE config trees — the running gateway reads the WSL2 one.
---

# OpenClaw (龙虾) WSL2 Gateway Maintenance

## The #1 pitfall: split-brain config
The live OpenClaw gateway runs **inside WSL2** (Ubuntu-22.04, default distro), managed by a
**systemd user service** `openclaw-gateway.service`. It reads config from `/home/jason2ykk/.openclaw/`.

The Windows-side `C:\Users\jason\.openclaw\` is a **different, independent tree** (different inodes —
NOT a symlink, NOT mounted). The Windows `openclaw` CLI is only a *client* that connects to the WSL2
gateway over `ws://127.0.0.1:18789`. Editing the Windows config does **nothing** to the live gateway.

**Always make changes under WSL2**, reached via:
`wsl -d Ubuntu-22.04 -e bash -lc '...'`

## Reload the gateway (after any config/skill/hook change)
```bash
wsl -d Ubuntu-22.04 -e bash -lc 'systemctl --user restart openclaw-gateway.service'
```
- It is a systemd **user** service — no sudo. `restart` stops + starts it; channels drop ~seconds then reconnect.
- `openclaw gateway restart` from Windows does NOT work (looks for a Windows schtasks service that isn't installed).
- Verify after: `wsl -d Ubuntu-22.04 -e bash -lc 'openclaw gateway health'` and `openclaw hooks list`.

## hooks schema (easy to get wrong → gateway fails to start)
Correct structure in `openclaw.json`:
```json
"hooks": {
  "internal": {
    "enabled": true,
    "entries": {
      "self-improvement": { "enabled": true }
    }
  }
}
```
- WRONG: `{"self-improvement": {"enabled": true}}` (no `internal`/`entries` wrapper) →
  gateway refuses to start: `Invalid config at .../openclaw.json: - hooks: Invalid input`.
- Edit JSON safely with python3 (no jq in WSL2 by default):
  `python3 -c "import json;p='...';c=json.load(open(p,encoding='utf-8'));c['hooks']={...};json.dump(c,open(p,'w',encoding='utf-8'),indent=2,ensure_ascii=False)"`

## The "managed" self-improvement hook is NOT bundled in the WSL2 package
`openclaw hooks info self-improvement` returns "not found" because the WSL2 openclaw npm package
doesn't ship that hook. To enable it you must copy the hook files from the skill:
```bash
# skill already in WSL2 skills dir:
cp -r /home/jason2ykk/.openclaw/skills/self-improving-agent/hooks/openclaw/. \
      /home/jason2ykk/.openclaw/hooks/self-improvement/
systemctl --user restart openclaw-gateway.service
# now `openclaw hooks list` shows "self-improvement ✓ ready (managed)"
```

## Adding a user skill to the live gateway
```bash
cp -r <skill_src> /home/jason2ykk/.openclaw/skills/<skill_name>/
systemctl --user restart openclaw-gateway.service
```
(Audit any skill's hook/scripts for safety before copying — prefer Node-builtins-only hooks,
no `exec`/`rm`/network exfiltration.)

## .learnings (self-learning store) lives in the WORKSPACE
`/home/jason2ykk/.openclaw/workspace/.learnings/` needs three files:
`LEARNINGS.md`, `ERRORS.md`, `FEATURE_REQUESTS.md`. Add the missing one from the skill's `assets/`.

## Before editing anything — back up
```bash
B=/home/jason2ykk/.openclaw/backup_$(date +%Y%m%d_%H%M%S); mkdir -p "$B"
cp /home/jason2ykk/.openclaw/openclaw.json "$B/"
# (skip set -e; grep returning 0-matches aborts under set -e)
```

## Quick diagnostics
- Is gateway up? `wsl -d Ubuntu-22.04 -e bash -lc 'ss -ltnp | grep 18789'` (listener = node pid) and `openclaw gateway health`.
- Which config is live? `readlink -f /home/jason2ykk/.openclaw/openclaw.json` and compare inode with the Windows path via `stat -c %i`.
- Processes: `ps -eo pid,ppid,lstart,cmd | grep -i openclaw`.
- PowerShell `Get-NetTCPConnection -LocalPort 18789` gives FALSE NEGATIVES (native Win can't see WSL2 ns listener) — use `netstat -ano | grep 18789` from git-bash or `ss` inside WSL2.

## RECOVERY: gateway crash-loop from a bad plugin / config (battle-tested 2026-07-14)
Symptom in `journalctl --user -u openclaw-gateway.service`:
`plugins.load.paths: plugin: plugin path not found: <path>` → `status=1/FAILURE` →
`Start request repeated too quickly` → service **DOWN** (all channels offline).

Root cause pattern = **config-before-artifact**: a `plugins.entries.<x>` + `plugins.load.paths:["./plugins/<x>"]`
+ `plugins.allow[+x]` got written to `openclaw.json` BEFORE the plugin dir actually existed.
`./plugins/<x>` resolves to `/home/jason2ykk/plugins/<x>` (relative to home), not `~/.openclaw/extensions/`.

Surgical fix (preserves all OTHER recent changes — do NOT blindly restore a whole old `.bak`):
```bash
wsl -d Ubuntu-22.04 -e bash -lc '
set +e; CFG=/home/jason2ykk/.openclaw/openclaw.json
B=/home/jason2ykk/.openclaw/backup_$(date +%Y%m%d_%H%M%S)_crashfix; mkdir -p "$B"; cp "$CFG" "$B/"
python3 - "$CFG" <<PY
import json,sys; p=sys.argv[1]; c=json.load(open(p,encoding="utf-8")); pl=c.get("plugins",{})
X="agent-bus"   # <-- offending plugin id
ld=pl.get("load",{}); pl_paths=[x for x in ld.get("paths",[]) if X not in x]
if pl_paths: ld["paths"]=pl_paths; pl["load"]=ld
else: ld.pop("paths",None); pl.pop("load",None) if not ld else pl.__setitem__("load",ld)
pl.get("entries",{}).pop(X,None)
if X in pl.get("allow",[]): pl["allow"]=[x for x in pl["allow"] if x!=X]
c["plugins"]=pl; json.dump(c,open(p,"w",encoding="utf-8"),indent=2,ensure_ascii=False); print("fixed")
PY
python3 -c "import json;json.load(open(\"'$CFG'\"));print(\"JSON_VALID\")"
systemctl --user reset-failed openclaw-gateway.service   # MUST clear crash-loop counter or restart is refused
systemctl --user restart openclaw-gateway.service; sleep 6
systemctl --user is-active openclaw-gateway.service; openclaw gateway health'
```
Verify clean: `journalctl --user -u openclaw-gateway.service --since "2 min ago" | grep -iE "plugin path not found|FAILURE" || echo NONE_GOOD`
and `ss -ltn | grep 18789` (needs the node process up; non-root ss omits pid col but shows LISTEN).

**Prevention when (re)installing any local plugin**: (1) clone/npm-install to an ABSOLUTE path and confirm the dir exists FIRST; (2) `openclaw config validate` BEFORE restart; (3) keep the `.bak` and auto-revert if `is-active != active` within ~10s of restart.

## RECOVERY: gateway crash-loop after upgrade — Node too old + startup-migration failures (battle-tested 2026-07-15, v2026.6.11)
Symptom chain (peel layers one at a time; each fix reveals the next):
1. **Node too old** — journal: `openclaw requires Node >=22.22.3 <23 ... Detected: node 22.22.2`. Fix = apt patch upgrade (NodeSource): `sudo apt-get update && sudo apt-get install -y --only-upgrade nodejs` (needs sudo — Jason must run, sudo is NOT passwordless in WSL2). Verify `node -v`.
2. **Legacy memory-index conflict** — journal: `OpenClaw startup migrations did not complete cleanly ... Skipped Memory Core legacy memory index import for agent intel/ops/comms/sentinel because legacy rows could not be imported: legacy memory chunks rows conflict with canonical memory index rows`. `openclaw doctor --fix` does NOT resolve this (it only rewrites the recall store). Real fix = **archive the legacy sidecars, mirroring what the migration already did for `main`** (it renamed `memory/main.sqlite` → `main.sqlite.migrated`). So rename the still-active ones: `cd ~/.openclaw/memory && mv intel.sqlite intel.sqlite.migrated && mv ops.sqlite ops.sqlite.migrated && mv comms.sqlite comms.sqlite.migrated && mv sentinel.sqlite sentinel.sqlite.migrated`. Safe because the conflict message itself proves canonical rows already exist; the `.sqlite` is the redundant legacy sidecar.
3. **Codex binding sidecars** — journal: `did not complete cleanly ... Left Codex binding sidecar in place because its session is owned by agent harness openclaw: agents/main|sentinel/sessions/<uuid>.jsonl.codex-app-server.json`. Migration refuses to auto-remove them. Fix = archive them too: `find ~/.openclaw/agents -name "*.codex-app-server.json"` then `mv <file> <file>.migrated` for each. Safe — the underlying `.jsonl` session stays; codex re-binds on next use.
4. **Stale migration lease lock** — journal: `startup migrations are already running for this state directory; retry after <ISO8601 timestamp>`. The lock is a **lease ROW inside `~/.openclaw/state/openclaw.sqlite`** (NOT a file in `~/.openclaw/locks/`, which only holds `oauth-refresh`), with a ~3.5-min TTL. No sqlite3 CLI in WSL2 by default → do NOT hand-edit the DB. Instead: **`systemctl --user stop` the service (wait until `is-active`=`inactive`/`failed`, ~6s), wait until the printed TTL timestamp passes, then a SINGLE `systemctl --user start`.** The stampede is caused by systemd `Restart=` re-launching a new node every ~5-6s; each failed attempt renews the lease so it never clears. Once layers 1-3 are fixed AND the lease has expired, the first single instance acquires the lock, migrates cleanly (~5s), and serves — a SUCCESSFUL instance is never restarted, so no stampede.

Full loop each round: `systemctl --user stop ...; sleep 6; systemctl --user reset-failed ...; <archive files>; systemctl --user start ...; sleep 20; ss -ltn | grep 18789; openclaw gateway health`.
**Success looks like**: `[gateway] http server listening (17 plugins ...)`, `[gateway] ready`, `NRestarts=0`, `ss` shows 18789 LISTEN, `openclaw gateway health` → `OK`.
**Always back up first**: `cp -r ~/.openclaw/memory <B>/`, the 2 codex sidecars, and `~/.openclaw/state/openclaw.sqlite{,-wal,-shm}` into `~/.openclaw/backup_<ts>_memfix/`.

### ⚠️ WSL2-via-Git-Bash gotcha (bit us repeatedly 2026-07-15)
When running `wsl -d Ubuntu-22.04 -- bash -lc '...'` FROM the WorkBuddy/Git-Bash side, **shell variable assignments and loop vars are silently eaten** — `TS=$(date ...); B=".../$TS"` yields empty `B`, and `for a in intel ops ...; do ... "$a.sqlite"` gives empty `$a` (prints `.sqlite absent` for every item). `$(...)` command substitution inside `echo` works, but `VAR=...` assignment + later `$VAR` and `for`-loop vars do NOT survive reliably. **Fix = use fully literal commands with NO shell variables** (hardcode timestamps/paths, write out each `mv` explicitly). This is why the backup and the 4 renames must be spelled out one-by-one.
