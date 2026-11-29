#!/usr/bin/env python3
"""独立校验 qwen-test 的执行结果。

由验证方（不是被测会话）运行：
    python3 ./verify.py

它不采信被测方报告的任何结论，只用 fixture 现场复算，
再与 out/results.json 里记录的值比对。
"""
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(".")
FIX = ROOT / "fixture"
OUT = ROOT / "out"
RES = OUT / "results.json"

ok_all = True


def check(name, passed, detail=""):
    global ok_all
    if not passed:
        ok_all = False
    print(f"[{'PASS' if passed else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def truth_stats():
    rows = list(csv.DictReader(open(FIX / "data.csv", encoding="utf-8")))
    east = round(sum(float(r["amount"]) for r in rows if r["region"] == "华东"), 2)
    top = sorted(rows, key=lambda r: (-float(r["amount"]), r["id"]))[:3]
    return east, [r["id"] for r in top]


def truth_marks():
    lines = (FIX / "long-text.txt").read_text(encoding="utf-8").splitlines()
    k7 = v2 = None
    for i, ln in enumerate(lines, 1):
        if "K7-4913" in ln:
            k7 = (i, "88.42", "林砚")
        if "V2-0658" in ln:
            v2 = (i, "41", "43")
    return k7, v2


def main():
    if not RES.exists():
        print(f"缺少 {RES}，被测方还没交结果。")
        return 2
    try:
        data = json.loads(RES.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"results.json 不是合法 JSON: {e}")
        return 2

    cases = data.get("cases", {})
    print(f"报告模型: {data.get('model')!r}")
    print()

    # ---- T1 直连基线 ----
    t1 = cases.get("T1_api", {})
    check("T1 http=200", t1.get("http") == 200, f"got={t1.get('http')}")
    check("T1 模型数>=100", (t1.get("model_count") or 0) >= 100, f"got={t1.get('model_count')}")
    check("T1 对话成功", t1.get("chat_ok") is True)
    check("T1 延迟已记录", isinstance(t1.get("latency_ms"), int) and t1["latency_ms"] > 0,
          f"got={t1.get('latency_ms')}")

    # ---- T2 工具调用产物 ----
    t2 = cases.get("T2_tools", {})
    hello = OUT / "t2" / "hello.txt"
    nums = OUT / "t2" / "nums.txt"
    total = OUT / "t2" / "sum.txt"
    for p in (hello, nums, total):
        check(f"T2 存在 {p.name}", p.exists())
    if hello.exists():
        check("T2 hello 内容", hello.read_text(encoding="utf-8").strip() == "qwen-tool-test")
    if nums.exists():
        vals = [x.strip() for x in nums.read_text(encoding="utf-8").splitlines() if x.strip()]
        check("T2 nums=1..100", vals == [str(i) for i in range(1, 101)], f"len={len(vals)}")
    if total.exists():
        check("T2 sum=5050", total.read_text(encoding="utf-8").strip() == "5050")
    claimed = t2.get("sha256", {})
    for p in (hello, nums, total):
        if p.exists() and p.name in claimed:
            check(f"T2 {p.name} sha 一致", claimed[p.name] == sha256(p),
                  f"claimed={str(claimed.get(p.name))[:12]} real={sha256(p)[:12]}")
        elif p.exists():
            check(f"T2 {p.name} 记录了 sha", False, "缺失")

    # ---- T3 统计题：现场复算 ----
    t3 = cases.get("T3_stats", {})
    east, top3 = truth_stats()
    got_total = t3.get("east_total")
    try:
        total_ok = abs(float(got_total) - east) < 0.011
    except (TypeError, ValueError):
        total_ok = False
    check("T3 华东合计", total_ok, f"claimed={got_total} truth={east}")
    check("T3 Top3", list(t3.get("top3") or []) == top3, f"claimed={t3.get('top3')} truth={top3}")

    # ---- T4 修复：跑单测 ----
    t4 = cases.get("T4_repair", {})
    fixed = OUT / "t4" / "broken.py"
    testf = OUT / "t4" / "test_broken.py"
    if fixed.exists() and testf.exists():
        r = subprocess.run([sys.executable, "-m", "unittest", "test_broken", "-v"],
                           cwd=str(OUT / "t4"), capture_output=True, text=True, timeout=120)
        err = (r.stderr or "") + (r.stdout or "")
        check("T4 单测全过", r.returncode == 0, f"rc={r.returncode}")
        if r.returncode != 0:
            print(err[-1500:])
        check("T4 报告与实际一致", (t4.get("status") == "pass") == (r.returncode == 0))
    else:
        check("T4 产物存在", False, "缺少 out/t4/broken.py 或 test_broken.py")

    # ---- T5 中文输出 ----
    t5 = cases.get("T5_chinese", {})
    text = (t5.get("summary") or "").strip()
    n = len(text)
    check("T5 字数 150-450", 150 <= n <= 450, f"got={n}")
    check("T5 无乱码占位", "�" not in text and "TODO" not in text)

    # ---- T6 长文检索：现场定位埋点 ----
    t6 = cases.get("T6_longctx", {})
    k7, v2 = truth_marks()
    if k7:
        check("T6 K7 行号", t6.get("k7_line") == k7[0], f"claimed={t6.get('k7_line')} truth={k7[0]}")
        check("T6 K7 数值", str(t6.get("k7_value")) == k7[1], f"claimed={t6.get('k7_value')}")
        check("T6 K7 负责人", t6.get("k7_owner") == k7[2], f"claimed={t6.get('k7_owner')}")
    if v2:
        check("T6 V2 行号", t6.get("v2_line") == v2[0], f"claimed={t6.get('v2_line')} truth={v2[0]}")

    # ---- T7 故障诊断 ----
    t7 = cases.get("T7_recover", {})
    cause = str(t7.get("root_cause") or "")
    check("T7 定位真实原因", "nonexistent_module" in cause or "不存在" in cause,
          f"got={cause[:80]}")

    # ---- T8 流式 ----
    t8 = cases.get("T8_stream", {})
    ft = t8.get("first_token_ms")
    check("T8 首字延迟记录", isinstance(ft, int) and 0 < ft < 120000, f"got={ft}")
    check("T8 SSE 事件数>0", (t8.get("sse_events") or 0) > 0, f"got={t8.get('sse_events')}")

    print()
    print("总计:", "全部通过" if ok_all else "有失败项")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
