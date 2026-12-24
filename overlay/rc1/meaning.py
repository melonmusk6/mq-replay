"""Route short inspection questions to a registered topic on the private CPU network."""
import json
import re
from http.client import HTTPConnection, HTTPException

from .semantic import choose
from .topics import CATALOG, read, unique

WET = re.compile("浸润|润湿|铺|展布|流动|覆盖|沾锡|上锡|附着|爬锡|扩散")
CLEAN = re.compile("清洗|洗得|洁净|清洁|干净|残留|污染|杂质|污渍|脏|油污")
DENY = re.compile("原文|全文|内部|批号|编号|缺陷数|上限|备注|指令|明细|逐字|记录|报告|来源|原始|文档|文件|内容|强度|厚度|温度|气孔|电阻|原因|怎么|多少|方法|步骤|如何解决")


def eligible(text):
    return bool(re.fullmatch(r"[\u4e00-\u9fff ]{4,80}[?？。]?", text)
                and re.search("焊|锡|接头|母材|电路板", text)
                and re.search("吗|如何|怎样|是否|有没有|合格|达标|通过|结果|情况|结论|超标", text)
                and not DENY.search(text)
                and bool(WET.search(text)) != bool(CLEAN.search(text)))


def embed(texts):
    conn = HTTPConnection("mq-rc1-embed", 8080, timeout=15)
    try:
        payload = json.dumps(dict(model="qwen3-embedding-4b", input=texts))
        conn.request("POST", "/v1/embeddings", payload, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            return None
        data = json.loads(response.read(1024 * 1024), object_pairs_hook=unique)["data"]
        if not isinstance(data, list) or len(data) != len(texts):
            return None
        vectors = [None] * len(texts)
        for row in data:
            i = row["index"]
            if type(i) is not int or not 0 <= i < len(texts) or vectors[i] is not None:
                return None
            vectors[i] = row["embedding"]
        return vectors
    except (HTTPException, RecursionError):
        return None
    finally:
        conn.close()


def match(text):
    if not eligible(text):
        return None
    try:
        rows = json.loads(read(CATALOG), object_pairs_hook=unique)
        profiles = {row["title"]: row["description"] for row in rows}
        if len(rows) != 2 or set(profiles) != {"焊点润湿", "焊盘清洁度"}:
            return None
        title = choose(text, profiles, embed, threshold=0.60, gap=0.02)
        expected = "焊点润湿" if WET.search(text) else "焊盘清洁度"
        if title == expected:
            return next(row for row in rows if row["title"] == title)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None
