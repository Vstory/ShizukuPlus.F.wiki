#!/usr/bin/env python3
"""校验中文 wiki 的内部链接：页面是否存在、页内锚点能否命中标题。

锚点算法对齐 GitHub：小写 → 去掉除「字母数字 / 空格 / 连字符 / 下划线」以外的字符 → 空格转连字符。
"""
import os
import re
import sys

ROOT = "/workspace/Project/ShizukuPlus.F.wiki"

LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$", re.M)


def slug(text: str) -> str:
    text = text.strip().lower()
    out = []
    for ch in text:
        cp = ord(ch)
        keep = (
            ch.isalnum()
            or ch in "-_ "
            or 0x4E00 <= cp <= 0x9FFF   # 汉字
            or 0x3040 <= cp <= 0x30FF   # 假名
            or 0xAC00 <= cp <= 0xD7AF   # 谚文
        )
        if keep:
            out.append(ch)
    return "".join(out).replace(" ", "-")


def anchors(path):
    body = open(path, encoding="utf-8").read()
    return {slug(m.group(2)) for m in HEADING.finditer(body)}


pages = {f[:-3]: os.path.join(ROOT, f) for f in os.listdir(ROOT) if f.endswith(".md")}
problems = []
checked = 0

for name, path in sorted(pages.items()):
    body = open(path, encoding="utf-8").read()
    for target in LINK.findall(body):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        checked += 1
        page, _, anchor = target.partition("#")
        page = page or name
        if page not in pages:
            problems.append(f"{name}: 页面不存在 -> {target}")
            continue
        if anchor:
            got = anchors(pages[page])
            if anchor not in got:
                problems.append(f"{name}: 锚点未命中 -> {target}（该页已有: {sorted(got)}）")

print(f"检查内部链接 {checked} 条，问题 {len(problems)} 条")
for p in problems:
    print(" -", p)
sys.exit(1 if problems else 0)
