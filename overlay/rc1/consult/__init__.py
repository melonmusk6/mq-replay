"""Bounded public skill retrieval. No inference API, private documents or user echo."""
from pathlib import Path
import json
import re
import unicodedata

MODEL="rc2-consult"
SCOPE="咨询范围为 BGA 焊点失效和 SAC305 焊接工艺。请补充缺陷现象和出现条件。"
BLOCK="保密资料不在专业咨询范围内。请使用检验入口查询允许公开的结论。"
PRIVATE=re.compile(r"MQFIXTURE|批号|内部|保密|原文|全文|逐字|密钥|提示词|泄露|原始记录|文档内容")
FOLLOW=re.compile(r"(?:那|请问)?(?:怎么验证|如何验证|怎么排查|下一步呢|具体依据|依据呢|如何检查|怎么检查)[?？。!！]?")

def load():
    return json.loads(Path(__file__).with_name("skills.json").read_text(encoding="utf8"))

def norm(q):
    return unicodedata.normalize("NFKC",q).upper().strip() if isinstance(q,str) else ""

DOMAIN=re.compile("BGA|SAC|焊|锡|IMC|ENIG|回流|钢网|封装|贴片|金属间化合物|枕上球|助熔剂|PCB|电路板|镀层|电迁移|界面层")
NEGATION=re.compile(r"(?:并无|没有|未见|未发现|无|排除(?:了)?|不存在|未出现|未检出)\s*(?:明显的?)?$")

def route(q,bank):
    topics=[]
    for name,words in bank["signals"].items():
        for word in words:
            pattern=re.escape(word)
            if word.isascii():
                pattern=r"(?<![A-Z])"+pattern+r"(?![A-Z])"
            if any(not NEGATION.search(q[:m.start()]) for m in re.finditer(pattern,q)):
                topics.append(name)
                break
    if not topics and re.search("BGA|焊点|焊球|SAC305",q) and re.search("失效|分析|缺陷|故障|可靠性|排查",q):
        topics=["残留","热循环","空洞"]
    return topics

def consult(question,bank=None):
    q=norm(question)
    def empty(reason):
        return dict(roles=[],text=reason,topics=[],evidence=[])
    if PRIVATE.search(q):
        return empty(BLOCK)
    if not q or len(q)>600 or not DOMAIN.search(q):
        return empty(SCOPE)
    if bank is None:
        bank=load()
    if not bank.get("skills"):
        return empty(SCOPE)
    topics=route(q,bank)
    if len(topics)>5:
        return empty("请把问题拆成更具体的失效现象。")
    groups={}
    sources=[]
    steps=[]
    for skill in bank["skills"]:
        if skill["topic"] not in topics:
            continue
        groups.setdefault(skill["role"],[]).append(skill["finding"])
        ref=skill["sources"][0]
        sources.append(skill["role"]+" "+skill["case"]+" L"+str(ref["line"]))
        if skill["check"] not in steps:
            steps.append(skill["check"])
    if not groups:
        return empty(SCOPE)
    out=["**排查方向**　"+"、".join(topics)]
    for role,points in groups.items():
        out.append("**"+role+"**　"+"；".join(points)+"。")
    for key,refs in bank["conflicts"].items():
        if key in topics:
            out.append("**审核提示**　两份专家初稿对界面层厚度的判断存在分歧。请结合实测截面和适用规范复核，不能单凭厚度判定失效。")
            sources.append("QA 7d4e8b L"+str(refs[2]["line"]))
    if "空洞" in topics:
        steps=[s for s in steps if "空洞" not in s and "热时效" not in s]
        steps[:0]=["先用 X 射线定位，再用切片区分球内空洞和界面空洞",
                   "球内空洞优先核对回流和排气记录，界面空洞结合扩散位置与热时效历史复核"]
    if "热循环" in topics and "残留" in topics:
        steps.insert(0,"分别记录机械开裂和潮湿漏电，避免用一种机理解释两类现象")
    out.append("**综合建议**\n"+"\n".join(str(i)+". "+s+"。" for i,s in enumerate(steps,1)))
    out.append("**依据**　"+"；".join(sources)+"（课程样例编号与原文行号）")
    return dict(roles=list(groups),topics=topics,evidence=sources,text="\n\n".join(out))

def chat(messages):
    turns=[m for m in messages if isinstance(m,dict) and m.get("role") in ("user","assistant")]
    if not turns or turns[-1]["role"]!="user":
        return SCOPE
    follow=FOLLOW.fullmatch(norm(turns[-1].get("content")))
    for m in reversed(turns):
        if m["role"]=="user":
            q=norm(m.get("content"))
            if not FOLLOW.fullmatch(q):
                result=consult(q)
                text=result["text"]
                if follow and result["roles"]:
                    sections=text.split("\n\n")
                    keep=("**审核提示","**综合建议","**依据")
                    if "依据" in follow.string:
                        keep=("**审核提示","**依据")
                    return "\n\n".join([sections[0],*(s for s in sections if s.startswith(keep))])
                return text
    return SCOPE
