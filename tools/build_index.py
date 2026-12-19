"""Build a self-contained directory from the curated Markdown list."""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ITEM = re.compile(r"^\s*(?:[-*]+|\d+\.)\s+\[(.+?)\]\((https?://[^\s]+?)\)(?:[\s，]+(.+))?\s*$")
MATRIX = re.compile(r"^\| \[.+?\]\((https?://[^)]+)\)\s*\|(.+)\|\s*$")


def plain(value):
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"[\U0001F000-\U0001FAFF\uFE0F]", "", value)
    return " ".join(value.replace("**", "").replace("\u2014", ",").replace(chr(96), "").split()).strip(" -,，")


def catalogue(markdown):
    entries, matrix = {}, {}
    topic = section = ""
    fence = False
    for line in markdown.splitlines():
        if line.startswith(chr(96) * 3):
            fence = not fence
        if fence:
            continue
        if line.startswith("## "):
            topic = plain(line[3:])
            section = ""
            if topic.startswith(("Deprecated / Archived", "Contributing")):
                break
        elif line.startswith("### "):
            section = plain(line[4:])
        if not topic or topic == "Contents":
            continue
        match = MATRIX.match(line)
        if match:
            cols = [v.strip() for v in match[2].split("|")]
            if len(cols) == 6:
                matrix[match[1].rstrip("/")] = dict(zip(
                    ["purpose", "offline", "word", "mcp", "skill", "license"], cols))
            continue
        match = ITEM.match(line)
        if not match:
            continue
        name, url, desc = match.groups()
        parts = urlsplit(url)
        if not parts.hostname or parts.username or parts.password or parts.hostname == "example.com":
            continue
        key = url.rstrip("/")
        row = entries.setdefault(key, dict(name=plain(name), url=url, topics=[], sections=[],
                                           chinese=False, opened=False, description=""))
        if topic not in row["topics"]:
            row["topics"].append(topic)
        if section and section not in row["sections"]:
            row["sections"].append(section)
        row["chinese"] |= topic.startswith(("Chinese LegalTech", "China ")) or "China" == section
        row["opened"] |= "[open source]" in (desc or "").lower()
        if not row["description"]:
            row["description"] = plain((desc or "").replace("**[Open Source]**", ""))
    return [dict(entry, capabilities=matrix.get(k, {})) for k, entry in entries.items()]


def build():
    data = catalogue((ROOT / "README.md").read_text(encoding="utf-8"))
    print(len(data), "entries,", sum(r["chinese"] for r in data), "in China sections,",
          sum(r["opened"] for r in data), "open source labels,",
          sum(bool(r["capabilities"]) for r in data), "matrix rows")
    if not data:
        raise ValueError("No resources found")
    template = (ROOT / "tools/directory.html").read_text(encoding="utf-8")
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("CATALOGUE_JSON", encoded)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    out = ROOT / "docs/index.html"
    result = build()
    if ap.parse_args().write:
        out.parent.mkdir(exist_ok=True)
        out.write_text(result, encoding="utf-8", newline="\n")
    elif not out.exists() or out.read_text(encoding="utf-8") != result:
        raise SystemExit("Stale index. Run python tools/build_index.py --write")
