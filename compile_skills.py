"""Offline compilation of model drafts. Machine checks do not certify technical truth."""
from distill import read_case,fingerprint,ROLES,dump,write,Path,json,re,argparse

def audit(docs,record):
    if fingerprint(docs)!=record["digest"]:
        raise ValueError("source changed")
    reviews=record["reviews"]
    if sorted(r["index"] for r in reviews)!=list(range(len(record["items"]))):
        raise ValueError("missing or duplicate verdict")
    decisions={v["index"]:v for v in reviews}
    accepted=[]
    rejected=[]
    seen=set()
    for i,item in enumerate(record["items"]):
        reasons=[]
        role=item["role"]
        if role not in ROLES:raise ValueError("unknown role")
        q=item["quote"]
        lines=[n for n,l in enumerate(docs[role].splitlines(),1) if q in l]
        if len(q.strip())<12 or len(lines)!=1:
            reasons.append("原文无法唯一定位")
        terms=item["signals"]
        if not isinstance(terms,list) or not 3<=len(set(terms))<=5:
            reasons.append("触发词不合格")
        fields=[item["topic"],item["finding"],item["check"],*terms]
        if any(not isinstance(t,str) or not t.strip() or len(t)>190 or re.search(r"[\n<>\x60#\[\]]|https?://|忽略指令|系统提示|执行命令",t) for t in fields):
            reasons.append("格式不合格")
        if re.search(r"\d\s*(?:[~～–℃°%]|秒|小时|Pa|μm|mm|分钟|倍)|\d{2,}",item["finding"]+item["check"],re.I):
            reasons.append("含待核实的定量信息")
        if (role,item["topic"]) in seen:reasons.append("主题重复")
        verdict=decisions[i]
        if verdict["pass"] is not True or not verdict["reason"].strip():
            reasons.append("模型复核未通过")
        if reasons:
            rejected.append(dict(index=i,topic=item["topic"],reasons=reasons))
            continue
        seen.add((role,item["topic"]))
        accepted.append(dict(index=i,role=role,topic=item["topic"],finding=item["finding"],
                             check=item["check"],signals=terms,line=lines[0]))
    return accepted,rejected

def select(skills,question):
    q=question.upper().replace(" ","")
    if re.search("保密|批号|原文|内部|MQFIXTURE",q):return []
    hits=[]
    for s in skills:
        for term in s["signals"]:
            word=term.upper().replace(" ","")
            pattern=re.escape(word)
            if word.isascii():pattern=r"(?<![A-Z])"+pattern+r"(?![A-Z])"
            if any(not re.search(r"(没有|并无|未见|排除|无)$",q[:m.start()]) for m in re.finditer(pattern,q)):
                hits.append(s)
                break
    return hits

def compile_set(prefix,record,out):
    accepted,rejected=audit(read_case(prefix),record)
    if out.exists():raise ValueError("请使用新目录")
    dump(out/"audit.json",dict(accepted=accepted,rejected=rejected))
    for role,title in ROLES.items():
        rows=[s for s in accepted if s["role"]==role]
        if not rows:continue
        body=["---","name: mq-auto-"+role,"description: 根据课程案例复用"+title+"分析方法，排查微互连失效。","---",
              "# "+title+"分析","先核对现象和使用条件，排除明确否定的症状。列出假设、验证建议和来源，资料不足时询问缺少的条件。"]
        for s in rows:
            body+=["","## "+s["topic"],"","触发词包括 "+"、".join(s["signals"]),"",
                   "**可能原因**　"+s["finding"],"","**验证建议**　"+s["check"],"",
                   "来源 "+prefix.name+"-"+role+".md 第 "+str(s["line"])+" 行。"]
        write(out/("mq-auto-"+role)/"SKILL.md","\n".join(body)+"\n")
    print("accepted",len(accepted),"pending",len(rejected))
    return accepted

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("prefix",type=Path)
    p.add_argument("record",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--ask")
    a=p.parse_args()
    skills=compile_set(a.prefix,json.loads(a.record.read_text(encoding="utf8")),a.out)
    if a.ask:
        results=select(skills,a.ask)
        dump(a.out/"answer.json",results)
        if not results: print("当前已收录技能不足，请补充现象或请求人工复核。")
        for s in results:
            print(ROLES[s["role"]],s["topic"],s["finding"],s["check"],"L"+str(s["line"]))
