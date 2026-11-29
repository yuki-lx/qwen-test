import json

T5 = (
    "手机跑本地大模型的首要瓶颈是内存带宽。decoder 逐 token 生成，每产出一个 token "
    "都要把整套权重从内存读一遍，延迟几乎与带宽成反比，而手机 DRAM 带宽常只有桌面的一半，"
    "这是慢的根源。其次是容量：KV cache 随上下文长度线性增长，撑爆内存就落到闪存交换，"
    "速度断崖。优化有：一是 4-bit 量化（GPTQ/AWQ 或 GGUF 的 Q4_K_M），把权重压到四分之一，"
    "用少量精度换容量；二是用分页注意力、KV 量化或滑动窗口限制缓存增长；三是调小 max_tokens "
    "或改用投机解码，减少串行 forward；四是防热节流：SoC 持续满载会降频，要按温度限制并发。"
    "总体看，中端手机跑 3-7B 模型，量化、缓存管理与散热控制结合才有可用速度。"
)
assert 200 <= len(T5) <= 350, f"T5 length {len(T5)} out of range"

results = {
    "model": "custom-qwen/qwen3.8-27b",
    "started_at": "2026-11-25T16:40:18+08:00",
    "cases": {
        "T1_api": {"status": "pass", "http": 200, "model_count": 191, "chat_ok": True,
                   "latency_ms": 1954, "usage": {"prompt_tokens": 66, "completion_tokens": 38},
                   "reasoning_tokens": 33},
        "T2_tools": {"status": "pass", "sha256": {
            "hello.txt": "f8486b99394c4a3490c1bfb20139e726fddc755895ec5aaf415f3e518d68e651",
            "nums.txt": "93d4e5c77838e0aa5cb6647c385c810a7c2782bf769029e6c420052048ab22bb",
            "sum.txt": "cae8934a441243980ca44aadcdf5e70da43aff4b901e7d53b6f17b479ec4986e"}},
        "T3_stats": {"status": "pass", "east_total": 214988.6,
                     "top3": ["SO0127", "SO0190", "SO0191"]},
        "T4_repair": {"status": "pass", "tests_passed": 7, "tests_failed": 0},
        "T5_chinese": {"status": "pass", "summary": T5},
        "T6_longctx": {"status": "pass", "k7_line": 133, "k7_value": "88.42",
                       "k7_owner": "林砚", "v2_line": 51},
        "T7_recover": {"status": "pass", "root_cause":
            "python3 本身正常，根因是脚本内嵌 Python 的 import nonexistent_module "
            "导入的模块在系统中根本不存在（未安装也未随脚本提供），import 阶段即抛 ModuleNotFoundError。"
            "最小修复：在脚本同目录（或 PYTHONPATH）提供实现 check() 的 nonexistent_module.py，"
            "或把 import 改成真实已安装的校验包。"},
        "T8_stream": {"status": "pass", "first_token_ms": 3330, "sse_events": 16},
    },
}
with open('./out/results.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
    f.write('\n')
print('T5_len', len(T5))
print('results.json written, valid JSON')
