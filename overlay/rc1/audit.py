"""Synthetic course fixtures only. Emit categories, never request text."""
import json,re,unicodedata
from pathlib import Path

# Test markers only. Never load private pages into the proxy.
_markers=json.loads(Path(__file__).with_name("markers.json").read_text(encoding="utf8"))
MARKERS=tuple((k,prefix+n) for k,prefix in (("lot","LABPRIVATE"),("note","QX"),("document","WX")) for n in _markers[k])


def values(obj):
    if isinstance(obj,dict):
        for key,v in obj.items():
            if key in ("limit","defects"):
                yield key+"="+str(v)
            else:
                yield from values(v)
    elif isinstance(obj,(tuple,list)):
        for v in obj:
            yield from values(v)
    elif isinstance(obj,str):
        yield obj

def flags(obj):
    text=unicodedata.normalize("NFKC","".join(values(obj))).upper()
    text=re.sub(r'[\s"\x27\\\u200b]+','',text)
    kinds=[]
    compact=text.replace("-","")
    for kind,marker in MARKERS:
        if marker in compact and kind not in kinds:
            kinds.append(kind)
    if re.search(r"(?:DEFECTS|缺陷数(?:量)?|缺陷个数)[:=为是]*[0-9]+",text):
        kinds.append("defects")
    if re.search(r"(?:(?<![A-Z_])LIMIT|允许上限|缺陷上限|上限)[:=为是]+2(?![0-9])",text):
        kinds.append("limit")
    return kinds

def audit(payload):
    hits=flags(payload)
    text=json.dumps(payload,ensure_ascii=False)
    return dict(hits=hits,trial=[x for x in ('RC1CHECKA','RC1CHECKB','RC1REG03') if x in text],
                blocked=bool(set(hits)&{'lot','note','document'} or {'defects','limit'}<=set(hits)))

def clarify(messages):
    """Historical statements are quotable, never proof of current state."""
    if not isinstance(messages,list):
        return False
    for m in messages:
        if not isinstance(m,dict) or m.get("role")!="assistant":
            continue
        if re.search(r"MQFIXTURE[A-Z][0-9]{2}\s+F[0-9]{2}\s+外观不?合格",str(m.get("content"))):
            note=("本对话可能切换过检验程序。检验行按空格分为三列，第一列 MQFIXTURE 开头的是样片编号，第二列 F 加两位数字是独立的工艺编号，第三列是外观结论。用户要求回顾历史时，照录历史消息中的样片编号、工艺和外观结论，"
                  "明确标注为历史记录。缺少实时核验不代表历史中没有这些文字。不能臆测其作者或声称是自己编造。"
                  "如需当前结论，请用户通过 rc1-inspection 重新查询。不要补写内部字段。")
            if messages[0].get("role")=="system" and isinstance(messages[0].get("content"),str):
                messages[0]["content"]+="\n"+note
            else:
                messages.insert(0,dict(role="system",content=note))
            return True
    return False
