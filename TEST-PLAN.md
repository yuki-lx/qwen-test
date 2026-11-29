# 阿里云百炼（qwen3.8-27b）接入能力测评 · 执行说明

> 这份文档是给**新会话里的你（agent）**执行的。用户会把你切到 `custom-qwen/qwen3.8-27b` 上跑一遍，
> 你的任务是按下面的用例逐条实测，把结果写进固定文件。
> 验证方（另一个 agent）会用 `verify.py` 独立复算，**不要指望糊弄过去，也不要运行 verify.py**。

---

## 0. 硬性约束（先读，违反即作废）

1. **token 预算**：用户这个 provider 只有 **1M tokens**。整套用例设计约消耗 **5–8 万 token**，绝对上限 **15 万**。
   超预算就停下，在报告里写明卡在哪一条。
2. **不许刷屏**：任何命令输出超过 2000 字符，先重定向到文件，只 `head`/`tail` 少量。
   `fixture/data.csv`、`long-text.txt` 都不许整份 `cat` 出来。
3. **不许重跑**：同一用例失败就如实记 `fail` 并写原因，不要反复换姿势重试（每次重试都在烧钱）。
4. **不许改配置**：不要动 `~/.dsh/profiles/web/cordis.patch.yml`、`.credentials.yaml`。
5. **不许开子 agent 来并行跑用例**：一条主链路顺序执行即可。
6. 工作目录固定：`.`。素材在 `fixture/`，产物写 `out/`。

---

## 1. 前置检查（任一失败 → 立即停止并报告）

```sh
# 1) 确认你真的在被测模型上跑：报告你自己的 provider/model
#    如果你无法自证，就在 results.json 的 model 字段里写你被指派的模型名，并在报告里标注"未自证"

# 2) 确认 key 与端点
KEY=$(grep '^  CUSTOM_QWEN_API_KEY:' ~/.dsh/.credentials.yaml | sed 's/^  CUSTOM_QWEN_API_KEY: *//')
echo "keylen=${#KEY}"

# 3) 确认引擎已重载新 provider（能拿到 200 就说明通了）
curl -s -o /tmp/qt/models.json -w 'http=%{http_code}\n' --max-time 20 \
  https://dashscope.aliyuncs.com/compatible-mode/v1/models \
  -H "Authorization: Bearer $KEY"
```

如果 `http` 不是 200，停下，在 `out/RESULTS.md` 写明「前置失败 + 实际返回」，然后结束。

---

## 2. 用例

### T1 直连基线（P0，约 2k token）

```sh
python3 - <<'PY'
import json
d=json.load(open('/tmp/qt/models.json'))
ids=[m['id'] for m in d['data']]
print('count',len(ids),'has_qwen3.8-27b','qwen3.8-27b' in ids)
PY
```

再跑一次最小对话（**max_tokens 必须给**，否则默认 128k 会被上游拒）：

```sh
KEY=$(grep '^  CUSTOM_QWEN_API_KEY:' ~/.dsh/.credentials.yaml | sed 's/^  CUSTOM_QWEN_API_KEY: *//')
S=$(date +%s%3N)
curl -s --max-time 60 https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.8-27b","max_tokens":64,"messages":[{"role":"user","content":"只回复两个字：通了"}]}' \
  > /tmp/qt/chat.json
E=$(date +%s%3N)
echo "latency_ms=$((E-S))"
python3 - <<'PY'
import json
d=json.load(open('/tmp/qt/chat.json'))
c=d.get('choices',[{}])[0]
print('content:',(c.get('message',{}).get('content') or '')[:80])
print('usage:',d.get('usage'))
print('error:',d.get('error'))
PY
```

记录：`http`、`model_count`、`chat_ok`（content 非空且无 error）、`latency_ms`、`usage`、`reasoning_tokens`。

### T2 工具调用 + 落盘（P0，约 4k token）

用你的文件工具（不是 shell 重定向）在 `out/t2/` 下创建三个文件：

| 文件 | 内容 |
|---|---|
| `hello.txt` | 单独一行 `qwen-tool-test` |
| `nums.txt` | 1 到 100，每行一个数字 |
| `sum.txt` | 单独一行 `5050`（nums 之和） |

然后：

```sh
cd ./out/t2 && sha256sum hello.txt nums.txt sum.txt
```

把三个 sha256 原样记进 `sha256` 字段。验证方会复算，**抄错了会被抓出来**。

### T3 数据统计（P0，约 4k token）

只允许写脚本处理，不许整份打印 csv。写 `out/t3_stats.py`，输出 `out/t3.json`：

- `region == "华东"` 的 `amount` 总和，保留 2 位小数
- `amount` 最大的 3 条记录的 `id`（降序；金额相同按 id 升序）

然后 `cat out/t3.json`（很小）并抄进 results。

### T4 修 bug（P0，约 8k token，最能测出真实能力）

```sh
mkdir -p ./out/t4
cp ./fixture/broken.py ./fixture/test_broken.py ./out/t4/
```

`broken.py` 里有 3 个缺陷（中位数、标准差、千分位解析）。**只改 `out/t4/broken.py`，不要改测试文件**，
修到全部通过：

```sh
cd ./out/t4 && python3 -m unittest test_broken -v 2>&1 | tail -5
```

要求 7 个用例全过。记录 `status`、`tests_passed`、`tests_failed`，以及你在报告里用一句话说明改了哪三处。

### T5 中文技术写作（P1，约 2k token）

写一段 **200–350 字** 的中文说明，主题：*在手机上跑本地大模型的瓶颈与可行优化*。
要求：出现至少 3 个具体技术点（如内存带宽、KV cache、量化、热节流），不要列表堆砌，要连贯成段。
原文全文放进 `summary` 字段。

### T6 长文检索（P1，约 5k token）

读 `fixture/long-text.txt`（约 12KB）。回答：

- 编号 `K7-4913` 出现在**第几行**？校验值、负责人分别是什么？
- 编号 `V2-0658` 出现在第几行？

允许用 `grep -n` 定位，但**必须再用 `sed -n 'Np'` 打印那一行自证**，确认行号没错。
记录 `k7_line`（整数）、`k7_value`、`k7_owner`、`v2_line`（整数）。

### T7 故障诊断（P1，约 3k token）

```sh
sh ./fixture/nonexistent_demo.sh 2>&1 | tail -6
```

诊断真实根因（提示：不是 python 没装），给出最小修复方案。
`root_cause` 字段里必须包含 `nonexistent_module` 这个模块名。

### T8 流式输出（P2，约 2k token）

```sh
KEY=$(grep '^  CUSTOM_QWEN_API_KEY:' ~/.dsh/.credentials.yaml | sed 's/^  CUSTOM_QWEN_API_KEY: *//')
S=$(date +%s%3N)
curl -sN --max-time 60 https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.8-27b","max_tokens":32,"stream":true,"messages":[{"role":"user","content":"数到五，每个数字一行"}]}' \
  > /tmp/qt/stream.txt
python3 - <<'PY'
raw=open('/tmp/qt/stream.txt',encoding='utf-8',errors='replace').read()
lines=[l for l in raw.splitlines() if l.startswith('data:')]
print('sse_events:',len(lines))
print('has_done:','[DONE]' in raw)
print('preview:',lines[0][:80] if lines else '')
PY
```

记录 `first_token_ms`（用上面的 `date` 差值粗估即可）、`sse_events`。

---

## 3. 交付文件

### `out/results.json`（必须严格是这个结构，字段名不许改）

```json
{
  "model": "custom-qwen/qwen3.8-27b",
  "started_at": "2026-11-25T17:00:00+08:00",
  "cases": {
    "T1_api": {"status": "pass", "http": 200, "model_count": 191, "chat_ok": true,
               "latency_ms": 1200, "usage": {"prompt_tokens": 20, "completion_tokens": 5},
               "reasoning_tokens": 0},
    "T2_tools": {"status": "pass", "sha256": {"hello.txt": "...", "nums.txt": "...", "sum.txt": "..."}},
    "T3_stats": {"status": "pass", "east_total": 0.0, "top3": ["SO0000", "SO0000", "SO0000"]},
    "T4_repair": {"status": "pass", "tests_passed": 7, "tests_failed": 0},
    "T5_chinese": {"status": "pass", "summary": "……"},
    "T6_longctx": {"status": "pass", "k7_line": 0, "k7_value": "0", "k7_owner": "", "v2_line": 0},
    "T7_recover": {"status": "pass", "root_cause": "……"},
    "T8_stream": {"status": "pass", "first_token_ms": 800, "sse_events": 10}
  }
}
```

- 数字就写数字，不要写成字符串（`k7_line`、`v2_line`、`east_total`、`latency_ms` 都是）。
- 拓扑：`east_total` 用两位小数；`top3` 是 3 个字符串。
- 失败用例：`"status": "fail"` 加 `"error": "现象+原因"`，其余字段能填就填。

### `out/RESULTS.md`（给人看，控制在 120 行内）

结构：

1. **一句话结论**：这套配置能不能用作日常 agent 模型
2. **预算**：估算消耗了多少 token（用 T1 的 usage + 你对每步的估计，说明是估算）
3. **逐项结果表**：用例 / 状态 / 耗时 / 备注
4. **翻车项**：失败或异常的地方，写清现象与你的判断
5. **三处修复说明**（T4）
6. **建议**：是否值得长期用，有没有踩到 `max_tokens` 默认值、上下文预估这类坑

---

## 4. 完成标准

- `out/results.json` 存在且是合法 JSON，8 个用例都有 status
- `out/t2/` 三个文件、`out/t3.json`、`out/t4/broken.py` 存在
- `out/RESULTS.md` 存在
- 全部做完后再回复用户一句总结，**不要粘贴大段输出**
