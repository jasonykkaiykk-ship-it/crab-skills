#!/usr/bin/env python3
"""
crab_sweep.py — 螃蟹(WorkBuddy)侧 session-end 错误扫掠。

设计来源: 龙虾(OpenClaw) self-improvement hook 机制蓝图
(见 _reviews/WB2OC-20260715-235000-learn-openclaw-selfimprove-hook_review.md)。

行为(严格遵守龙虾给的安全红线):
- opt-in: 仅当 --learnings-dir 指向的 .learnings/ 存在时才工作;否则静默退出。
- 只 append,绝不覆盖 ERRORS.md。
- 写前红脱敏(secret 形状)。
- 单次最多 5 条摘录,每条截断 200 字符。
- 跳过本次运行内重复、以及 ERRORS.md 已存在的摘录。
- 自身故障自吞,绝不破坏网关/配置/其他文件。
- 不读密钥、不改配置、不重启、不跑 --fix。

数据来源(可组合):
- --transcript PATH   一个 JSONL 或纯文本记录(行级扫掠)
- --text "..."        直接粘贴的错误行(多行用 \\n 分隔)
- --scan-dir DIR      默认扫螃蟹项目 memory 日log(真实错误记录源)
- --since YYYY-MM-DD  仅扫该日期及之后的日log

仅依赖 Python 标准库,可在隔离 venv 或系统 python 运行。
"""
import argparse
import glob
import os
import re
import sys
from datetime import datetime, date

# ---- 13 类错误模式(龙虾 taxonomy, specific -> generic) ----
PATTERNS = [
    (re.compile(r"command not found", re.I), "shell.command-not-found"),
    (re.compile(r"no such file", re.I), "fs.no-such-file"),
    (re.compile(r"permission denied", re.I), "fs.permission-denied"),
    (re.compile(r"ModuleNotFoundError", re.I), "deps.module-not-found"),
    (re.compile(r"npm ERR!", re.I), "deps.npm-error"),
    (re.compile(r"Traceback", re.I), "runtime.python-exception"),
    (re.compile(r"SyntaxError", re.I), "runtime.syntax-error"),
    (re.compile(r"TypeError", re.I), "runtime.type-error"),
    (re.compile(r"Exception", re.I), "runtime.exception"),
    (re.compile(r"fatal:", re.I), "vcs.fatal-error"),
    (re.compile(r"exit code|non-zero", re.I), "shell.nonzero-exit"),
    (re.compile(r"error:|Error:|ERROR:", re.I), "runtime.error"),
    (re.compile(r"failed|FAILED", re.I), "runtime.failure"),
]

# ---- 红脱敏: secret 形状 ----
REDACT_RE = [
    re.compile(r"(api_key|token|secret|password|authorization)\s*[=:]\s*\S+", re.I),
    re.compile(r"Bearer\s+\S+", re.I),
    re.compile(r"ghp_\w+", re.I),
    re.compile(r"github_pat_\w+", re.I),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]+", re.I),
    re.compile(r"AKIA[0-9A-Z]{16}", re.I),
    re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", re.I),
    re.compile(r"\b[A-Za-z0-9]{40,}\b"),  # 长不透明串
]

MAX_EXCERPTS = 5
MAX_LEN = 200


def redact(s: str) -> str:
    for rx in REDACT_RE:
        s = rx.sub("<redacted>", s)
    return s


def classify(line: str):
    for rx, key in PATTERNS:
        if rx.search(line):
            return key
    return None


def norm(excerpt: str) -> str:
    return excerpt.strip()[:60].lower()


def existing_excerpts(errors_path: str) -> set:
    out = set()
    if not os.path.isfile(errors_path):
        return out
    in_fence = False
    try:
        with open(errors_path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                if ln.lstrip().startswith("```"):
                    in_fence = not in_fence
                    continue
                # 真正的错误摘录在 ``` 围栏内,仅收录这些行作去重指纹
                if in_fence:
                    out.add(norm(ln))
    except Exception:
        pass
    return out


def next_err_id(errors_path: str, today: str) -> str:
    prefix = f"ERR-{today}-"
    maxn = 0
    if os.path.isfile(errors_path):
        try:
            with open(errors_path, "r", encoding="utf-8", errors="replace") as f:
                for ln in f:
                    m = re.match(r"##\s+\[" + re.escape(prefix) + r"(\d+)\]", ln)
                    if m:
                        maxn = max(maxn, int(m.group(1)))
        except Exception:
            pass
    return f"{prefix}{maxn + 1:03d}"


def collect_lines(args):
    lines = []
    if args.text:
        lines.extend(args.text.split("\n"))
    if args.transcript and os.path.isfile(args.transcript):
        try:
            with open(args.transcript, "r", encoding="utf-8", errors="replace") as f:
                lines.extend(f.readlines())
        except Exception:
            pass
    scan_dir = args.scan_dir
    if scan_dir and os.path.isdir(scan_dir):
        since = None
        if args.since:
            try:
                since = datetime.strptime(args.since, "%Y-%m-%d").date()
            except Exception:
                since = None
        for p in sorted(glob.glob(os.path.join(scan_dir, "*.md"))):
            base = os.path.basename(p)
            dm = re.match(r"(\d{4}-\d{2}-\d{2})\.md", base)
            if dm and since:
                try:
                    if datetime.strptime(dm.group(1), "%Y-%m-%d").date() < since:
                        continue
                except Exception:
                    pass
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    lines.extend(f.readlines())
            except Exception:
                pass
    return lines


def main():
    ap = argparse.ArgumentParser(description="螃蟹 session-end 错误扫掠(opt-in, 只append, 写前红脱敏)")
    ap.add_argument("--learnings-dir", default=os.path.expanduser("~/.workbuddy/.learnings"))
    ap.add_argument("--transcript", default=None)
    ap.add_argument("--text", default=None)
    ap.add_argument("--scan-dir", default=r"C:\Users\jason\WorkBuddy\Claw\.workbuddy\memory")
    ap.add_argument("--since", default=None)
    ap.add_argument("--dry-run", action="store_true", help="只打印将写入的条目,不落盘")
    args = ap.parse_args()

    # opt-in 闸门
    if not os.path.isdir(args.learnings_dir):
        print(f"[crab_sweep] opt-in: {args.learnings_dir} 不存在,跳过。")
        return 0

    errors_path = os.path.join(args.learnings_dir, "ERRORS.md")
    today = date.today().strftime("%Y%m%d")

    seen = existing_excerpts(errors_path)
    excerpts = []  # (text, key)
    for raw in collect_lines(args):
        line = raw.rstrip("\n")
        if not line.strip():
            continue
        key = classify(line)
        if not key:
            continue
        safe = redact(line)
        if len(safe) > MAX_LEN:
            safe = safe[:MAX_LEN] + "…"
        n = norm(safe)
        if n in seen:
            continue
        seen.add(n)
        excerpts.append((safe, key))
        if len(excerpts) >= MAX_EXCERPTS:
            break

    if not excerpts:
        print("[crab_sweep] 本轮未发现新错误摘录。")
        return 0

    block = build_entry(next_err_id(errors_path, today), excerpts)
    if args.dry_run:
        print("--- dry-run, 不落盘 ---")
        print(block)
        return 0

    try:
        header_needed = not os.path.isfile(errors_path)
        with open(errors_path, "a", encoding="utf-8") as f:
            if header_needed:
                f.write("# Errors\n\nCommand failures and integration errors.\n\n---\n\n")
            f.write(block)
        print(f"[crab_sweep] 已追加 {len(excerpts)} 条错误摘录到 {errors_path}")
    except Exception as e:
        print(f"[crab_sweep] 写盘失败(已自吞): {e}")
        return 1
    return 0


def build_entry(err_id: str, excerpts):
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    keys = sorted({k for _, k in excerpts})
    body = []
    body.append(f"## [{err_id}] workbuddy_session_sweep\n")
    body.append(f"**Logged**: {now}")
    body.append("**Priority**: medium")
    body.append("**Status**: pending")
    body.append("**Area**: config\n")
    body.append("### Summary")
    body.append(f"Session-end sweep detected {len(excerpts)} possible error(s) in recent crab activity.\n")
    body.append("### Error")
    body.append("```")
    for text, _ in excerpts:
        body.append(text)
    body.append("```\n")
    body.append("### Context")
    body.append("- Detected by crab-self-improvement sweep (task-end / manual trigger)")
    body.append(f"- Pattern-Keys: {', '.join(keys)}")
    body.append("- Excerpts are truncated and redacted; check source logs for full context\n")
    body.append("### Suggested Fix")
    body.append("Triage this entry. If real and non-obvious, keep it and fill in the fix. Otherwise mark resolved or delete it. For recurrences, grep Pattern-Key and fold into an existing entry.\n")
    body.append("### Metadata")
    body.append("- Source: workbuddy-error-sweep")
    body.append(f"- Pattern-Key: {keys[0] if keys else 'runtime.error'}")
    body.append("")
    body.append("---")
    body.append("")
    return "\n".join(body)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        # 自身故障自吞,绝不破坏其他东西
        print(f"[crab_sweep] 内部错误(已自吞,不影响其他流程): {e}")
        sys.exit(0)
