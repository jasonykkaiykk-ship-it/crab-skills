#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
unified_drift_audit.py  (WorkBuddy/螃蟹 authored, read-only, cleaned-lite)

PURPOSE
  One-shot READ-ONLY "config-state vs actual-state" drift audit across three
  OpenClaw-adjacent subsystems that share ONE Windows machine + WSL2 Ubuntu-22.04:

    1. CC Switch   (Claude Code / Codex / Gemini routing proxy on 127.0.0.1:15721)
    2. Codex       (OpenAI Codex Electron app, repointed to DeepSeek backend)
    3. Quota       (OpenClaw profile/quota cache staleness)

  It answers: "For each subsystem, does the CONFIGURATION claim match RUNTIME reality?"

STRICT BOUNDARIES (same class as reset_aware_probe.py)
  - Reads only. Writes NOTHING to disk (print to stdout; caller persists the report).
  - Does NOT modify any code/config, does NOT restart any service.
  - Does NOT send live API traffic. The only network action is a TCP connect()
    to 127.0.0.1:15721 to test if the port is open (no payload, no auth).
  - Does NOT read/touch any auth secret; cc_switch_status.py already redacts.

CRITICAL NAMESPACE NOTE (learned 2026-07-16)
  WSL2 and Windows have SEPARATE localhost network namespaces. A socket check run
  INSIDE WSL2 against 127.0.0.1:15721 tests the WSL2 namespace and will report
  "refused" even when the Windows-side CC Switch proxy IS listening. Therefore the
  authoritative port-listening check MUST run in the WINDOWS namespace. We achieve
  that by shelling out to powershell.exe (a Windows process) from inside this script.
  cc_switch_status.py, when run from WSL2, has this blind spot and may FALSELY report
  the proxy as down -- this audit surfaces that as a tooling finding, not a real drift.
"""

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

# ---- paths (WSL2 view) ----
CC_SWITCH_STATUS = os.path.expanduser(
    "~/.openclaw/workspace/tools/cc_switch_status.py")
RESET_AWARE_PROBE = "/mnt/d/_outbox/workbuddy_to_openclaw/tools/reset_aware_probe.py"
CODEX_CONFIG = "/mnt/c/Users/jason/.codex/config.toml"
PROXY_HOST = "127.0.0.1"
PROXY_PORT = 15721


def run(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:  # pragma: no cover
        return -1, "", str(e)


def extract_json(text):
    """Best-effort JSON extraction from mixed stdout."""
    text = text.strip()
    if not text:
        return None
    # try whole
    try:
        return json.loads(text)
    except Exception:
        pass
    # try from first { to last }
    s = text.find("{")
    e = text.rfind("}")
    if s != -1 and e != -1 and e > s:
        try:
            return json.loads(text[s:e + 1])
        except Exception:
            pass
    # try after ---JSON---
    m = re.search(r"---JSON---\s*(\{.*\})\s*$", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    return None


def windows_port_listening(host, port):
    """Authoritative listening check in the WINDOWS namespace via powershell.exe.

    Returns (bool_or_None, detail_string).
    None => check could not be performed from this environment.
    """
    ps = [
        "powershell.exe", "-NoProfile", "-Command",
        "Test-NetConnection -ComputerName %s -Port %d -InformationLevel Quiet"
        % (host, port),
    ]
    rc, out, err = run(ps, timeout=30)
    if rc != 0:
        return None, "powershell.exe unavailable from this env: %s" % err[:120]
    val = out.strip().lower()
    if val == "true":
        return True, "windows-namespace Test-NetConnection=True"
    if val == "false":
        return False, "windows-namespace Test-NetConnection=False"
    return None, "unparsed powershell output: %s" % out[:120]


def read_codex_config(path):
    """Read-only minimal TOML extraction (no tomllib dependency in py3.10)."""
    if not os.path.isfile(path):
        return {"exists": False, "error": "not found: %s" % path}
    try:
        txt = open(path, "r", encoding="utf-8", errors="replace").read()
    except Exception as e:
        return {"exists": True, "error": str(e)}

    def gv(key):
        m = re.search(r'^%s\s*=\s*[\'"]?([^\'"\n]+)[\'"]?' % re.escape(key),
                      txt, re.MULTILINE)
        return m.group(1).strip() if m else None

    return {
        "exists": True,
        "model_provider": gv(r"model_provider"),
        "model": gv(r"model"),
        "base_url": gv(r"base_url"),
        "wire_api": gv(r"wire_api"),
    }


def main():
    ap = argparse.ArgumentParser(description="Unified read-only drift audit")
    ap.add_argument("--json", action="store_true", help="emit machine JSON too")
    args = ap.parse_args()

    now = dt.datetime.now(dt.timezone.utc)
    lines = []
    L = lines.append

    L("=" * 92)
    L("UNIFIED READ-ONLY DRIFT AUDIT  (point-in-time, read-only, no writes/restarts)")
    L("now(UTC) = %s" % now.isoformat(timespec="seconds"))
    L("=" * 92)

    # ---------- 1. CC Switch ----------
    L("")
    L("[1] CC Switch  (routing proxy, expected on Windows 127.0.0.1:%d)" % PROXY_PORT)
    rc, out, err = run(["python3", CC_SWITCH_STATUS, "--json"], timeout=60)
    cc = extract_json(out) if rc == 0 else None
    cc_wsl_listening = None
    cc_cfg_enabled = None
    if isinstance(cc, dict):
        pp = cc.get("proxy_ports") or []
        cc_wsl_listening = any(
            isinstance(i, dict) and i.get("listening") for i in pp)
        st = cc.get("settings") or {}
        cc_cfg_enabled = st.get("enableLocalProxy")
        L("  config-state (from cc_switch_status.py):")
        L("    enableLocalProxy = %s" % cc_cfg_enabled)
        L("    WSL-namespace listening = %s  <-- BLIND: WSL localhost != Windows localhost"
          % cc_wsl_listening)
    else:
        L("  cc_switch_status.py: FAILED (rc=%s) -- treating as tool-unavailable, not 'not configured'"
          % rc)

    win_listen, win_detail = windows_port_listening(PROXY_HOST, PROXY_PORT)
    L("  actual-state (WINDOWS namespace, authoritative): listening = %s" % win_listen)
    L("    evidence: %s" % win_detail)

    cc_drift = False
    if cc_cfg_enabled and win_listen is False:
        cc_drift = True
        cc_sev = "P1"
        cc_note = "config enabled but Windows port closed"
    elif cc_cfg_enabled and win_listen is True:
        cc_drift = False
        cc_sev = "-"
        cc_note = ("NO DRIFT: config enabled AND Windows proxy listening. "
                   "NOTE: cc_switch_status.py (run in WSL2) FALSELY reports "
                   "not-listening due to WSL/Windows localhost namespace split "
                   "-- tooling blind spot, not a real fault.")
    else:
        cc_sev = "-"
        cc_note = "config state unclear / port check unavailable -- cannot assert drift"
    L("  >> drift = %s | severity = %s" % (cc_drift, cc_sev))
    L("     %s" % cc_note)

    # ---------- 2. Codex ----------
    L("")
    L("[2] Codex  (OpenAI Codex app, repointed to DeepSeek backend)")
    cx = read_codex_config(CODEX_CONFIG)
    if cx.get("exists"):
        L("  config-state (from config.toml):")
        L("    model_provider = %s" % cx.get("model_provider"))
        L("    model          = %s" % cx.get("model"))
        L("    base_url       = %s" % cx.get("base_url"))
        # upstream reachability == Windows proxy listening (Codex runs on Windows)
        cx_up_reachable = win_listen  # same port
        if cx.get("base_url") and ("%s:%d" % (PROXY_HOST, PROXY_PORT)) in (cx.get("base_url") or ""):
            if cx_up_reachable is True:
                cx_drift = False
                cx_sev = "-"
                cx_note = ("NO DRIFT: Codex upstream = CC Switch proxy 127.0.0.1:%d, "
                           "which IS listening on Windows. Local hop reachable. "
                           "(Proxy->DeepSeek upstream not probed: would need live "
                           "traffic, out of scope.)" % PROXY_PORT)
            elif cx_up_reachable is False:
                cx_drift = True
                cx_sev = "P1"
                cx_note = ("Codex upstream (CC Switch proxy) NOT listening on Windows "
                           "-- Codex(DeepSeek) cannot reach model.")
            else:
                cx_drift = False
                cx_sev = "-"
                cx_note = "upstream reachability unverifiable (Windows port check unavailable)"
        else:
            cx_drift = False
            cx_sev = "-"
            cx_note = "Codex base_url does not point at the audited proxy port; skip causal link"
    else:
        cx_drift = False
        cx_sev = "-"
        cx_note = "Codex config not found: %s" % cx.get("error")
    L("  >> drift = %s | severity = %s" % (cx_drift, cx_sev))
    L("     %s" % cx_note)

    # ---------- 3. Quota ----------
    L("")
    L("[3] Quota / Profile  (OpenClaw profile cache staleness)")
    rc2, out2, err2 = run(["python3", RESET_AWARE_PROBE, "--json"], timeout=60)
    q = extract_json(out2) if rc2 == 0 else None
    if isinstance(q, dict):
        cur = q.get("current_eligible", 0)
        ra = q.get("reset_aware_eligible", 0)
        tot = q.get("total", 0)
        L("  config/cache-state: quota probe stopped 07-10, all rows flagged stale -> eligible(baseline) = %d / %d"
          % (cur, tot))
        L("  actual-state (reset-aware, disk timestamps): eligible = %d / %d" % (ra, tot))
        q_drift = (cur == 0 and ra > 0)
        q_sev = "P1" if q_drift else "-"
        q_note = ("REAL DRIFT (namespace-independent): reset timestamps already passed, "
                  "so %d profiles should be eligible, but freshness-only rule excludes them "
                  "all (eligible=0). Root cause = staleness ignores reset expiry." % ra) if q_drift else \
                 "no material drift"
    else:
        q_drift = False
        q_sev = "-"
        q_note = "reset_aware_probe.py FAILED (rc=%s) -- tool-unavailable, not 'no drift'" % rc2
        cur = ra = tot = 0
    L("  >> drift = %s | severity = %s" % (q_drift, q_sev))
    L("     %s" % q_note)

    # ---------- summary ----------
    L("")
    L("=" * 92)
    L("SUMMARY  (point-in-time %s)" % now.isoformat(timespec="seconds"))
    L("  CC Switch : drift=%s sev=%s" % (cc_drift, cc_sev))
    L("  Codex     : drift=%s sev=%s" % (cx_drift, cx_sev))
    L("  Quota     : drift=%s sev=%s" % (q_drift, q_sev))
    n_drift = sum([cc_drift, cx_drift, q_drift])
    L("  REAL drift items = %d / 3" % n_drift)
    L("  TOOLING FINDING  : cc_switch_status.py run in WSL2 has a WSL/Windows localhost")
    L("                     namespace blind spot -> falsely reports proxy 'not listening'.")
    L("                     Verify port state in WINDOWS namespace (powershell Test-NetConnection).")
    L("=" * 92)

    report = "\n".join(lines)
    print(report)

    if args.json:
        print("\n---JSON---")
        print(json.dumps({
            "now_utc": now.isoformat(),
            "proxy_host": PROXY_HOST,
            "proxy_port": PROXY_PORT,
            "windows_proxy_listening": win_listen,
            "cc_switch": {"config_enabled": cc_cfg_enabled,
                          "wsl_listening": cc_wsl_listening,
                          "drift": cc_drift, "severity": cc_sev, "note": cc_note},
            "codex": {"model_provider": cx.get("model_provider"),
                      "model": cx.get("model"), "base_url": cx.get("base_url"),
                      "drift": cx_drift, "severity": cx_sev, "note": cx_note},
            "quota": {"total": tot, "current_eligible": cur,
                      "reset_aware_eligible": ra, "drift": q_drift,
                      "severity": q_sev, "note": q_note},
            "real_drift_count": n_drift,
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
