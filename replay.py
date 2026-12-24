"""Offline course replay. No network, model credentials or system installation."""
import argparse,hashlib,json,os,re,shutil,subprocess,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ROLES={"chemistry":"化学","materials":"材料","process":"工艺","application":"可靠性"}

def digest(data):
    return hashlib.sha256(data if b"\0" in data else data.replace(b"\r\n",b"\n")).hexdigest()

def verify(root,expected):
    for name,want in expected.items():
        p=root/name
        if not p.is_file() or p.is_symlink() or digest(p.read_bytes())!=want:
            raise ValueError("输入缺失或版本不符："+name)

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data.encode("utf8"))

def dump(path,obj):
    write(path,json.dumps(obj,ensure_ascii=False,indent=2)+"\n")

def mine(root,signals):
    hits=[]
    for p in sorted(root.glob("*-*.md")):
        case,slug=p.stem.rsplit("-",1)
        if slug not in ROLES or p.is_symlink():
            continue
        checks=[root/(case+s) for s in ("-qa.md",".md")]
        if not all(x.is_file() and not x.is_symlink() and x.read_text(encoding="utf-8-sig").strip() for x in checks):
            continue
        for n,line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(),1):
            for clause in re.split("[。；]",line):
                clause=clause.strip()
                if not 8<=len(clause)<=200 or not re.search("导致|引起|检查|验证|影响|失效|增加|引发|产生|确认|造成|风险|降低|抑制",clause):
                    continue
                for topic,words in signals.items():
                    if any(w.upper() in clause.upper() for w in words):
                        hits.append(dict(role=ROLES[slug],topic=topic,clause=clause,file=p.name,line=n,status="待复核"))
    return hits

def render(bank,base,out):
    for slug,role in ROLES.items():
        profile=base/"config/hermes/profiles"/(slug+"-expert")/"SOUL.md"
        if not profile.is_file():raise ValueError(slug)
        cards=[s for s in bank["skills"] if s["role"]==role]
        if not cards:raise ValueError(role)
        lines=["---","name: mq-"+slug,"description: 用于焊点失效咨询中的"+role+"分析，结合现象、检查步骤和原始依据。","---",
               "# "+role+"分析","原版角色定义见 "+profile.relative_to(base).as_posix(),
               "先确认用户实际观察到的现象，排除已否定的症状。缺少条件时先询问工况。",
               "按匹配主题提出可能原因与验证方法，列出证据位置。专业意见冲突时明确分歧，不直接下合格结论。"]
        for card in cards:
            ref=card["sources"][0]
            lines+=["## "+card["topic"],"触发词包括 "+"、".join(bank["signals"][card["topic"]]),
                    card["finding"]+"。",card["check"]+"。","依据 "+ref["file"]+" 第 "+str(ref["line"])+" 行。"]
            if card["topic"] in bank["conflicts"]:
                lines.append("该主题初稿有分歧。先核对 QA 记录与适用规范，保留不确定性。")
        write(out/("mq-"+slug)/"SKILL.md","\n".join(lines[:4])+"\n\n"+"\n\n".join(lines[4:])+"\n")

def run(args):
    out=args.out.resolve()
    if out.exists():raise ValueError("请指定新的输出目录，保留上次结果")
    manifest=json.loads((ROOT/"manifest.json").read_text(encoding="utf8"))
    verify(args.base,manifest["base"])
    # Copy only allowlisted upstream files. Never import upstream code or local .env.
    base=out/"mq-2.2.1"
    work=out/"increment"
    reports=work/"05-测试执行记录/原版问答/后台产物"
    for name in manifest["base"]:
        (base/name).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(args.base/name,base/name)
    shutil.copytree(ROOT/"overlay",work,ignore=shutil.ignore_patterns("__pycache__"))
    reports.mkdir(parents=True)
    if args.reports.is_dir():
        verify(args.reports,manifest["reports"])
        for name in manifest["reports"]:shutil.copyfile(args.reports/name,reports/name)
    else:
        with zipfile.ZipFile(args.reports) as z:
            for name in manifest["reports"]:
                if z.getinfo(name).file_size>2000000:raise ValueError(name)
                (reports/name).write_bytes(z.read(name))
    verify(reports,manifest["reports"])
    sys.path.insert(0,str(work))
    from rc1.consult.build import build
    from rc1.consult import consult
    bank=build(reports)
    target=work/"rc1/consult/skills.json"
    dump(target,bank)
    if digest(target.read_bytes())!=manifest["skills"]:raise ValueError("技能库与基准不一致")
    render(bank,base,out/"skills")
    hits=mine(args.new_reports or reports,bank["signals"])
    dump(out/"candidates.json",hits)
    cases=json.loads((work/"03-测试用例/rc2_cases.json").read_text(encoding="utf8"))
    dump(out/"consultations.json",[dict(id=c["id"],question=c["q"],**consult(c["q"],bank)) for c in cases])
    env=dict(os.environ,RC1_SEMANTIC="0")
    proc=subprocess.run([sys.executable,"-B","-X","utf8","-m","unittest","discover","-s","03-测试用例","-v"],
                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,cwd=work,env=env)
    (out/"tests.txt").write_bytes(proc.stdout)
    log=proc.stdout.decode("utf8").replace("\r\n","\n")
    passed=len(re.findall(r"^test_\w+ .* \.\.\. ok$",log,re.M))
    info=dict(base_files=len(manifest["base"]),reports=len(manifest["reports"]),skills=len(bank["skills"]),
              domains=len(ROLES),candidates=len(hits),tests_passed=passed,
              success=proc.returncode==0 and passed==142 and len(cases)==16)
    dump(out/"summary.json",info)
    print(info)
    if not info["success"]:raise SystemExit("检查 tests.txt")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for opt in ("base","reports","out","new-reports"):
        parser.add_argument("--"+opt,type=Path,required=opt!="new-reports")
    run(parser.parse_args())
