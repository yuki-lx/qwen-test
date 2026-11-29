"""统计工具：给一组金额求中位数与标准化值。含 3 个缺陷，请修复。"""
from statistics import mean


def median(values):
    """返回中位数。空列表应抛 ValueError。"""
    if not values:
        raise ValueError("median of empty sequence")
    s = sorted(values)
    n = len(s)
    if n % 2 == 1:
        return s[n // 2]
    return (s[n // 2 - 1] + s[n // 2]) / 2


def normalize(values):
    """返回 (x - mean) / std 的列表；std 为 0 时全部返回 0.0。"""
    m = mean(values)
    var = sum((x - m) ** 2 for x in values) / len(values)
    std = var ** 0.5
    if std == 0:
        return [0.0 for _ in values]
    return [(x - m) / std for x in values]


def parse_amounts(text):
    """把 "1,234.50; 88" 这样的字符串解析成浮点列表。"""
    out = []
    for part in text.split(";"):
        p = part.strip().replace(",", "")
        if not p:
            continue
        out.append(float(p))
    return out
