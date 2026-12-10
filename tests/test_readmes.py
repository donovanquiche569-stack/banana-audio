#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# ///
"""All versions of the README must agree with the English one: `uv run tests/test_readmes.py`.

Compares the commands, the links, the decimal numbers and the shape of each docs/README.*.md with README.md.
"""

import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parents[1]


def facts(path):
    text = path.read_text(encoding="utf-8")
    body = text.split("\n", 4)[4]  # without the title and the row of languages
    blocks = re.findall(r"```bash\n(.*?)```", body, re.S)
    prose = re.sub(r"```.*?```", "", body, flags=re.S)
    links = re.findall(r"\]\(([^)]+)\)", prose)
    plain = re.sub(r"\]\([^)]+\)|`[^`]*`", "", prose)
    return {
        "commands": [[line for line in block.splitlines() if not line.startswith("#")] for block in blocks],
        "links": Counter(link.removeprefix("../") for link in links if not link.startswith("#")),
        "links within the page": sum(link.startswith("#") for link in links),
        "code words": Counter(
            re.sub(r"projects/[^/]+/|https://[^/]*$", "", word) for word in re.findall(r"`([^`]+)`", prose)
        ),
        "decimal numbers": Counter(number.replace(",", ".") for number in re.findall(r"\d+[.,]\d+", plain)),
        "headings": [len(marks) for marks in re.findall(r"^(#+) ", prose, re.M)],
        "table rows": len(re.findall(r"^\|", prose, re.M)),
        "bullets": len(re.findall(r"^(?:- |\d\. )", prose, re.M)),
    }


def check_links(path):
    """Every file that is linked has to exist, and every link within the page needs its heading."""
    text = path.read_text(encoding="utf-8")
    slugs = {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
    for link in re.findall(r"\]\(([^)]+)\)", text):
        if link.startswith("#"):
            assert link[1:] in slugs, f"{path.name}: no heading for {link}"
        elif not link.startswith("http"):
            assert (path.parent / link).exists(), f"{path.name}: {link} does not exist"


if __name__ == "__main__":
    source = ROOT / "README.md"
    expected = facts(source)
    check_links(source)
    others = sorted((ROOT / "docs").glob("README.*.md"))
    for path in others:
        for name, value in facts(path).items():
            assert value == expected[name], f"{path.name}, {name}:\n  has      {value}\n  expected {expected[name]}"
        check_links(path)
        assert source.read_text(encoding="utf-8").count(f"(docs/{path.name})") == 1, (
            f"README.md does not link {path.name}"
        )
    print(f"README.md and its {len(others)} translations agree")
