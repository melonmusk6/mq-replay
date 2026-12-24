"""Compile reviewed clauses from two archived, public Hermes case studies."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / "05-测试执行记录/原版问答/后台产物"
BGA, SAC = "7d4e8b", "6e3c8a"
ROLES = {"化学":"chemistry","材料":"materials","工艺":"process","可靠性":"application"}

# Each row selects a reusable mechanism by clause boundaries, not a canned Q/A.
# Checks and synonym lists are authored locally. The compiler extracts the findings.
RULES = [
 ("热循环","材料",BGA,"在热循环中产生","复合失效","对比焊料与基板的热膨胀差异"),
 ("热循环","可靠性",BGA,"热循环疲劳是","沿晶界扩展","用切片比较边角焊点与中心焊点的裂纹路径"),
 ("残留","化学",BGA,"卤素活化剂残留","漏电流","比较清洗前后表面绝缘电阻"),
 ("残留","工艺",BGA,"残留过多","与漏电","查助焊剂、清洗批次和温湿偏压记录"),
 ("空洞","化学",BGA,"Cu 向 Sn","Kirkendall 空洞","检查切片中的界面位置及热时效历史"),
 ("空洞","工艺",BGA,"助焊剂挥发气体","界面空洞","用 X 射线定位，再用切片区分球内和界面空洞"),
 ("界面层","化学",BGA,"时效/热循环下","持续增厚","对比回流后与时效后的界面切片"),
 ("界面层","材料",BGA,"IMC 硬而脆","易萌生裂纹","实测界面厚度并标注裂纹起点"),
 ("镀层","材料",BGA,"ENIG（Ni/Au）","风险","检查镀层截面和断口是否存在富磷层"),
 ("电迁移","化学",BGA,"电子风力推动","电流拥挤处尤甚","对照电流方向查找空洞和凸起"),
 ("跌落","可靠性",BGA,"高应变率使","脆性断口","对比冲击前后的断口及焊盘损伤"),
 ("印刷","工艺",BGA,"钢网开口比","桥连","对比钢网开口、锡量和贴装偏移记录"),
 ("假焊","工艺",BGA,"器件或基板翘曲","假焊","用切片检查焊球与焊膏的结合面"),
 ("慢冷","材料",BGA,"Ag3Sn 第二相","抗疲劳寿命","对比不同冷却条件的金相组织"),
 ("慢冷","工艺",BGA,"慢冷则","抗热疲劳能力","核对实测冷却曲线与同批良品"),
 ("粉末","材料",SAC,"细粉增大","空洞倾向","对照焊膏粒径、开封时间与印刷记录"),
 ("粉末","工艺",SAC,"按封装类型设计开口比","锡膏体积","核查钢网开口和焊膏印刷检测结果"),
 ("裂纹","可靠性",BGA,"金相切片确认","IMC 厚度","定位裂纹起点，再区分界面开裂和焊盘损伤"),
]
SIGNALS = {
 "热循环":"热循环 温度循环 冷热 热疲劳 温循 热胀冷缩 温差 CTE",
 "残留":"助焊剂残留 漏电 绝缘电阻 离子污染 腐蚀 残留物",
 "空洞":"空洞 气孔 孔洞 气泡 空隙 VOID 柯肯达尔 KIRKENDALL",
 "界面层":"IMC 金属间化合物 界面层 化合物层",
 "镀层":"ENIG 黑盘 黑镍 镍金 镀金 表面处理",
 "电迁移":"电迁移 大电流 高电流 电流密度 电流拥挤",
 "跌落":"跌落 摔落 冲击 摔板 掉落",
 "印刷":"印刷 桥连 连锡 钢网 少锡 锡太少 锡不足 错位 锡量",
 "假焊":"翘曲 虚焊 假焊 枕头效应 枕上球 HIP NWO",
 "慢冷":"慢冷 冷却太慢 降温很慢 晶粒 冷却速度 冷却速率 缓冷",
 "粉末":"细粉 粉末 粒径 焊粉",
 "裂纹":"开裂 断裂 裂纹 断口 裂缝"
}

def extract(root, case, role, start, end):
    suffix = "-" + role if role else ""
    path = root / ("20261221-" + case + suffix + ".md")
    data = path.read_text(encoding="utf8")
    for no,line in enumerate(data.splitlines(),1):
        if start in line and end in line[line.index(start):]:
            i = line.index(start)
            snippet = line[i:line.index(end,i)+len(end)]
            return snippet,dict(file=path.name,line=no,digest=hashlib.sha256(data.encode()).hexdigest())
    raise ValueError((path.name,start,end))

def build(root=ARCHIVE):
    skills=[]
    reviews={}
    for case in (BGA,SAC):
        for role in ("qa",""):
            path=root/("20261221-"+case+("-qa" if role else "")+".md")
            if not path.read_text(encoding="utf8").strip():
                raise ValueError("missing review or synthesis")
        reviews[case]=hashlib.sha256((root/("20261221-"+case+"-qa.md")).read_text(encoding="utf8").encode()).hexdigest()
    for topic,role,case,start,end,check in RULES:
        finding,source=extract(root,case,ROLES[role],start,end)
        if len(finding)>125 or "\n" in finding or "μm" in finding:
            raise ValueError("review clause boundaries")
        if topic=="热循环" and role=="材料":
            finding="焊料与基板的热膨胀差异会"+finding
        if topic=="电迁移":
            finding="高电流密度下，"+finding
        skills.append(dict(topic=topic,role=role,case=case,finding=finding,check=check,sources=[source]))
    # Require actual conflicting drafts and QA review before publishing a warning.
    conflicts=[]
    for role,start,end in [("chemistry","过厚（约", "10μm"),("materials","过厚（>", "4 μm"),
                           ("qa","IMC 厚度阈值","关键冲突"),("","IMC 过厚阈值","10 μm")]:
        conflicts.append(extract(root,BGA,role,start,end)[1])
    return dict(skills=skills,signals={k:v.split() for k,v in SIGNALS.items()},
                reviews=reviews,conflicts={"界面层":conflicts})

if __name__=="__main__":
    data=build()
    (HERE/"skills.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(len(data["skills"]),"rules")
