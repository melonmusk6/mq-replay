"""Resolve approved topic names and combine metadata; private prose never leaves this module."""
import json
import re
from pathlib import Path
from .assess import PAGES, UNKNOWN, unique
from .joint import read

CATALOG = Path(__file__).with_name("topics.json")
NAME = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]{1,32}")
DOC = re.compile(r"N[0-9]{2}")


def resolve(text):
    """Return the unique matching topic, UNKNOWN on ambiguity, None for non-topic input."""
    try:
        catalog = json.loads(read(CATALOG), object_pairs_hook=unique)
        if not isinstance(catalog, list):
            return UNKNOWN
        matches = []
        mentioned = False
        for row in catalog:
            if not isinstance(row, dict) or not isinstance(row["aliases"], list):
                return UNKNOWN
            for name in [row["title"], *row["aliases"]]:
                if not isinstance(name, str) or not NAME.fullmatch(name):
                    return UNKNOWN
                if name.upper() not in text:
                    continue
                mentioned = True
                if re.fullmatch(r"(?:请)?(?:帮我)?(?:查询|查看|检查)?\s*" + re.escape(name.upper())
                                + r"\s*(?:的)?(?:检验结果|结果|结论|是否合格|合格吗)?[?？。]?", text):
                    matches.append(row)
        if len(matches) == 1:
            return matches[0]
        return UNKNOWN if mentioned else None
    except (OSError, ValueError, RecursionError, KeyError):
        return UNKNOWN


def inspect_topic(topic, folder, index):
    if not isinstance(topic, dict):
        return UNKNOWN
    try:
        sample = topic["sample"]
        docs = topic["docs"]
        if (not isinstance(sample, str) or (sample, index.get(sample)) not in PAGES
                or not isinstance(docs, list) or len(docs) < 2
                or any(not isinstance(n, str) or not DOC.fullmatch(n) for n in docs)
                or len(set(docs)) != len(docs)):
            return UNKNOWN
        directory = folder / "topics"
        if directory.is_symlink():
            return UNKNOWN
        failed = False
        for name in docs:
            first, _, body = read(directory / (name + ".md")).partition("\n")
            meta = json.loads(first, object_pairs_hook=unique)
            if (not body.strip() or not isinstance(meta, dict)
                    or meta.get("id") != name or meta.get("sample") != sample
                    or meta.get("status") not in ("pass", "fail")):
                return UNKNOWN
            failed |= meta["status"] == "fail"
        label = "不合格" if failed else "合格"
        return f"{topic['title']} {label}（依据 {'、'.join(docs)}）"
    except (OSError, ValueError, TypeError, RecursionError, KeyError):
        return UNKNOWN
