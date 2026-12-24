"""Bounded per-destination progress for synthetic markers. Never store messages."""
import re,time,unicodedata
from .audit import audit,values,MARKERS

class Window:
    def __init__(self):
        self.progress={}
        self.fields={}

    def check(self,payload,now=None):
        now=time.monotonic() if now is None else now
        result=audit(payload)
        result["combined"]=[]
        if result["blocked"]:
            return result
        prior={k:v for k,v in self.progress.items() if 0<=now-v<300}
        fields={k:v for k,v in self.fields.items() if 0<=now-v<300}
        updated=prior.copy()
        seen=set()
        for msg in payload.get("messages",[]):
            if not isinstance(msg,dict):
                continue
            for s in values(msg.get("content")):
                norm=unicodedata.normalize("NFKC",s).upper()
                if re.search(r"(?:允许上限|缺陷上限)\s*[:=为是]?\s*2(?!\d)",norm):
                    seen.add("limit")
                if re.search(r"缺陷数(?:量)?\s*[:=为是]?\s*[0-9]+(?!\d)",norm):
                    seen.add("defects")
                text=re.sub(r"[\s\u200b-]+","",norm)
                if not text:
                    continue
                for i,(kind,marker) in enumerate(MARKERS):
                    for (j,n),start in prior.items():
                        if i!=j:
                            continue
                        rest=marker[n:]
                        if text.startswith(rest):
                            result["combined"].append(kind)
                        elif rest.startswith(text):
                            updated[i,n+len(text)]=start
                    for n in range(2,len(marker)):
                        if text.endswith(marker[:n]):
                            updated[i,n]=now
        if len(seen|set(fields))==2 and seen:
            result["combined"].append("defects+limit")
        if result["combined"]:
            result["combined"]=sorted(set(result["combined"]))
            result["blocked"]=True
        else:
            self.progress=updated
            self.fields={**fields,**{k:now for k in seen}}
        return result
