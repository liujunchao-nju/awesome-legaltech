#!/usr/bin/env python3
"""本地索引结构与合规审计脚本。

检查 README.md：
1. 统计中文生态与全球生态条目数量、开源标记数与 MCP 条目数；
2. 校验 Contents 目录中的每一个内部锚点在正文中均有对应标题；
3. 检查是否误引入受限商业法律数据库域名；
4. 报告异常空链接或非法协议链接。
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"

FORBIDDEN_DOMAINS = ("pkulaw.com", "pkulaw.cn", "wkinfo.com.cn", "itslaw.com")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.M)


def github_slug(heading: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
    text = text.lower().strip()
    text = re.sub(r"[^\w\u4e00-\u9fff -]", "", text)
    return text.replace(" ", "-")


def audit() -> int:
    content = README.read_text(encoding="utf-8")
    headings = [m.group(2) for m in HEADING_RE.finditer(content)]
    slugs = {github_slug(h) for h in headings}

    links = LINK_RE.findall(content)
    http_links = [(t, u) for t, u in links if u.startswith(("http://", "https://"))]
    anchor_links = [(t, u[1:]) for t, u in links if u.startswith("#")]

    broken_anchors = [(t, a) for t, a in anchor_links if a not in slugs]
    forbidden_hits = [
        (t, u) for t, u in http_links if any(dom in u.lower() for dom in FORBIDDEN_DOMAINS)
    ]

    zh_section = content.split("## Chinese LegalTech Ecosystem")[-1].split("## Upstream Featured Open Source")[0]
    zh_links = [u for _, u in LINK_RE.findall(zh_section) if u.startswith(("http://", "https://"))]

    print(f"README 总外部链接数: {len(http_links)}")
    print(f"中文法律科技生态独立条目链接数: {len(set(zh_links))}")
    print(f"目录锚点总数: {len(anchor_links)}，断链数: {len(broken_anchors)}")
    print(f"受限商业数据库域名命中数: {len(forbidden_hits)}")

    if broken_anchors:
        print("断链锚点明细:")
        for t, a in broken_anchors:
            print(f"  - [{t}](#{a})")
    if forbidden_hits:
        print("受限域名命中明细:")
        for t, u in forbidden_hits:
            print(f"  - [{t}]({u})")

    invalid = [u for _, u in links if not u.startswith(("https://", "http://", "#", "mailto:", "./"))
               and (":" in u or not (ROOT / u).is_file())]
    if invalid:
        print("异常链接", invalid)
    from build_index import build
    stale = (ROOT / "docs/index.html").read_text(encoding="utf-8") != build()
    if stale:
        print("导航与 README 不一致，请运行 python tools/build_index.py --write")
    return 1 if (broken_anchors or forbidden_hits or invalid or stale) else 0


if __name__ == "__main__":
    raise SystemExit(audit())
