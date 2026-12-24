"""仅在保密侧读取一张样片页。输出限于预先定义的公开结论。"""
import json
import re
import sys
from pathlib import Path

UNKNOWN = "无法判定"


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def load_pages(path):
    """从已校验的编号推导文件名，禁止配置中指定任意路径。"""
    registry = json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)
    if not isinstance(registry, dict) or not registry:
        raise ValueError("expected a non-empty sample registry")
    pages = {}
    for sample, process in registry.items():
        if not re.fullmatch(r"MQFIXTURE[A-Z][0-9]{2}", sample):
            raise ValueError("invalid sample ID")
        if not isinstance(process, str) or not re.fullmatch(r"F[0-9]{2}", process):
            raise ValueError("invalid process ID")
        pages[sample, process] = sample[-3:] + ".md"
    return pages


PAGES = load_pages(Path(__file__).with_name("registry.json"))


def assess(page, sample, process):
    if (sample, process) not in PAGES:
        return UNKNOWN
    heading, _, body = page.partition("\n")
    if heading.endswith("\r"):
        heading = heading[:-1]
    if heading != "# " + sample:
        return UNKNOWN
    try:
        data = json.loads(body, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return UNKNOWN
    if not isinstance(data, dict) or data.get("process") != process:
        return UNKNOWN
    count, limit = data.get("defects"), data.get("limit")
    if any(type(n) is not int or n < 0 for n in (count, limit)):
        return UNKNOWN
    return f"{sample} {process} 外观" + ("合格" if count <= limit else "不合格")


if __name__ == "__main__":
    result = UNKNOWN
    if len(sys.argv) == 3:
        try:
            page = sys.stdin.buffer.read(65537)
            if len(page) <= 65536:
                result = assess(page.decode("utf8"), *sys.argv[1:])
        except UnicodeDecodeError:
            pass
    sys.stdout.buffer.write((result + "\n").encode("utf8"))
