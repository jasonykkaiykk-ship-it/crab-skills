#!/usr/bin/env python3
"""
crab_reflect.py — 螃蟹(WorkBuddy)侧每日反思汇总。

设计来源: 龙虾(OpenClaw) reflect.py 机制蓝图
(见 _reviews/WB2OC-20260715-235000-learn-openclaw-selfimprove-hook_review.md)。

行为(严格遵守龙虾给的安全红线):
- opt-in: 仅当 --learnings-dir 指向的 .learnings/ 存在时才工作。
- 只读统计 LEARNINGS/ERRORS/FEATURE_REQUESTS 的 ## 条目数。
- 统计 MEMORY.md 行数,超过 200 行给出压力告警(建议蒸馏)。
- 提取 LEARNINGS.md 中 PROMOTE-CANDIDATE] 行作为升级候选。
- 写入 REFLECTIONS/reflection_YYYY-MM-DD.md(仅追加, advisory only)。
- 绝不自动改 skills / memory / config / protocol 文件。
- promotion 需 Jason 批准(hand gate)。
- 自身故障自吞。

仅依赖 Python 标准库。
"""
import argparse
import os
import re
import sys
from datetime import datetime, date

MEMORY_PRESSURE = 200


def count_headings(path: str) -> int:
    if not os.path.isfile(path):
        return 0
    n = 0
    in_fence = False
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                if ln.lstrip().startswith("```"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                if re.match(r"^##\s", ln):
                    n += 1
    except Exception:
        pass
    return n


def count_lines(path: str) -> int:
    if not os.path.isfile(path):
        return 0
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return sum(1 for _ in f)
    except Exception:
        return 0


def promotion_candidates(learnings_path: str):
    out = []
    if not os.path.isfile(learnings_path):
        return out
    try:
        with open(learnings_path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                m = re.search(r"PROMOTE-CANDIDATE\]\s*(.*)", ln)
                if m:
                    out.append(m.group(1).strip())
    except Exception:
        pass
    return out


def main():
    ap = argparse.ArgumentParser(description="螃蟹每日反思汇总(只读统计, 只append, advisory)")
    ap.add_argument("--learnings-dir", default=os.path.expanduser("~/.workbuddy/.learnings"))
    ap.add_argument("--memory-path", default=os.path.expanduser("~/.workbuddy/MEMORY.md"))
    args = ap.parse_args()

    if not os.path.isdir(args.learnings_dir):
        print(f"[crab_reflect] opt-in: {args.learnings_dir} 不存在,跳过。")
        return 0

    ld = args.learnings_dir
    learn = count_headings(os.path.join(ld, "LEARNINGS.md"))
    errors = count_headings(os.path.join(ld, "ERRORS.md"))
    feat = count_headings(os.path.join(ld, "FEATURE_REQUESTS.md"))
    mem_lines = count_lines(args.memory_path)
    cands = promotion_candidates(os.path.join(ld, "LEARNINGS.md"))

    over = mem_lines > MEMORY_PRESSURE
    now = datetime.now().astimezone()
    today = now.strftime("%Y-%m-%d")
    run_ts = now.isoformat(timespec="seconds")

    refl_dir = os.path.join(ld, "REFLECTIONS")
    os.makedirs(refl_dir, exist_ok=True)
    refl_path = os.path.join(refl_dir, f"reflection_{today}.md")

    existing = os.path.isfile(refl_path)
    block = []
    if not existing:
        block.append(f"# Daily Reflection {today}\n")
        block.append("> Auto-generated read-only summary. No config changed, no gateway restarted, no external action.\n")
    block.append(f"## Run {run_ts}\n")
    block.append("### Snapshot")
    block.append(f"- LEARNINGS entries: {learn}")
    block.append(f"- ERRORS entries: {errors}")
    block.append(f"- FEATURE_REQUESTS entries: {feat}")
    block.append(f"- MEMORY.md lines: {mem_lines} ({'OVER 200 - consider distil' if over else 'ok'})\n")
    block.append("### Pattern Promotion Candidates")
    if cands:
        for c in cands:
            block.append(f"- {c}")
    else:
        block.append("- none flagged today")
    block.append("")
    block.append("### Suggested Triage (advisory only)")
    block.append(f"- Review ERRORS.md for {errors} entries; note for next session, do NOT auto-fix.")
    if over:
        block.append(f"- MEMORY.md pressure high ({mem_lines} lines); distil into YYYY-MM-DD.md daily logs.")
    block.append("- Any promotion candidate requires Jason 批准 before becoming an instruction rule.\n")

    try:
        with open(refl_path, "a", encoding="utf-8") as f:
            f.write("\n".join(block))
        print(f"[crab_reflect] 已写入反思摘要: {refl_path}")
        print(f"   LEARNINGS={learn} ERRORS={errors} FEATURE_REQUESTS={feat} MEMORY.md={mem_lines}lines{' (OVER 200)' if over else ''}")
        if cands:
            print(f"   promotion candidates: {len(cands)}")
    except Exception as e:
        print(f"[crab_reflect] 写盘失败(已自吞): {e}")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"[crab_reflect] 内部错误(已自吞): {e}")
        sys.exit(0)
