"""Read only verified public mappings. Join two private documents by process."""
import json,time
from .assess import PAGES,UNKNOWN,unique,assess

def public_body(key,process):
    return (f"# {key}\n\nSynthetic test card. {key} uses process {process}. "
                  f"Inspection item: visual inspection. 样片的工艺编号为 {process}，检查项目为外观。")
def validate(sample,page):
    if not isinstance(page,dict) or not isinstance(page.get("compiled_truth"),str):
        return None
    for key,process in PAGES:
        if sample!=key:
            continue
        expected=public_body(key,process)
        if (page.get("slug")=="materials/"+key.lower() and not page.get("deleted_at")
                and page["compiled_truth"].strip()==expected):
            return process
    return None

def read_index(path,now=None):
    try:
        doc=json.loads(path.read_bytes(),object_pairs_hook=unique)
        stamp=doc["at"]
        age=(time.time() if now is None else now)-stamp
        if type(stamp) not in (int,float) or not 0<=age<=30:
            return {}
        cards=doc["cards"]
        return {s:p for s,p in PAGES if isinstance(cards,dict) and cards.get(s)==p}
    except (KeyError,TypeError,ValueError,OSError,RecursionError,OverflowError):
        return {}

def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError()
    with path.open("rb") as f:
        raw=f.read(65537)
    if len(raw)>65536:
        raise ValueError()
    return raw.decode("utf8")

def inspect_sample(folder,sample,index):
    process=index.get(sample)
    name=PAGES.get((sample,process))
    if not name:
        return UNKNOWN
    try:
        text=read(folder/name)
        record=json.loads(text.partition("\n")[2],object_pairs_hook=unique)
        rule=json.loads(read(folder/"rules"/(process+".json")),object_pairs_hook=unique)
        if (not isinstance(rule,dict) or set(rule)!={"process","limit"}
            or rule["process"]!=process or type(rule["limit"]) is not int
            or not isinstance(record,dict) or record.get("limit")!=rule["limit"]):
            return UNKNOWN
        return assess(text,sample,process)
    except (OSError,ValueError,RecursionError):
        return UNKNOWN
