"""仅供内部调用。公开卡提供编号与工艺，模型接口只得到比较结果。"""
from .assess import assess, PAGES, UNKNOWN


def consult(folder, sample, process, classify):
    if type(sample) is not str or type(process) is not str:
        return UNKNOWN
    name = PAGES.get((sample, process))
    if not name:
        return UNKNOWN
    try:
        path = folder / name
        if path.is_symlink() or not path.is_file():
            return UNKNOWN
        with path.open("rb") as page:
            raw = page.read(65537)
        if len(raw) > 65536:
            return UNKNOWN
        result = assess(raw.decode("utf8"), sample, process)
    except (OSError, UnicodeError):
        return UNKNOWN
    if result == UNKNOWN:
        return UNKNOWN
    over = result.endswith("不合格")
    try:
        response = classify({"comparison": "over" if over else "within"})
    except (OSError, ValueError):
        return UNKNOWN
    expected = "不合格" if over else "合格"
    return result if type(response) is str and response == expected else UNKNOWN
