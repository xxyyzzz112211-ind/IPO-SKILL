"""Single-writer checkpoint journal. Each commit records only new, immutable artifacts."""
import argparse
import csv
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile


def check(ok, why):
    if not ok:
        raise ValueError(why)


def key(k):
    check(isinstance(k,str) and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,95}",k)
          and k not in ("DONE","INIT"),"invalid unit ID")
    return k


def stamp():
    return datetime.now(timezone(timedelta(hours=5,minutes=30))).isoformat(timespec="seconds")


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for piece in iter(lambda:f.read(1048576),b""):
            h.update(piece)
    return h.hexdigest()


def file(root,name):
    p=Path(name)
    check(not p.is_absolute() and ".." not in p.parts and p.parts and
          p.parts[0] not in ("STATE.json","PROGRESS.md","checkpoints") and
          all(not (root/q).is_symlink() for q in [p,*p.parents]),
          "need safe relative artifact path")
    p=(root/p).resolve()
    check(p.is_relative_to(root.resolve()) and p.is_file(),"artifact missing from checkpoint")
    return p


def describe(p):
    d={"sha256":sha(p),"bytes":p.stat().st_size}
    check(d["bytes"]>0,"empty file")
    if p.suffix.lower()==".csv":
        with p.open(encoding="utf-8-sig",newline="") as f:
            rows=csv.reader(f,strict=True)
            h=next(rows,None)
            check(h and len(h)==len(set(h)) and all(h),"bad CSV header")
            n=0
            for r in rows:
                check(len(r)==len(h),"inconsistent CSV row")
                n+=1
            d["rows"]=n
    if p.suffix.lower()==".json":
        obj=json.loads(p.read_text(encoding="utf-8-sig"))
        if isinstance(obj,list):
            d["rows"]=len(obj)
    return d


def atomic(root,name,data):
    with tempfile.NamedTemporaryFile("wb",dir=root,delete=False) as f:
        f.write(data.encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,root/name)


def progress(s):
    return "# Verified work\n\n"+"".join(
        f"- {u['at']} | {u['id']} | {u['check']} | next {u['next']}\n" for u in s["units"])


def publish(root,s):
    atomic(root,"STATE.json",json.dumps(s,ensure_ascii=False,indent=2)+"\n")
    atomic(root,"PROGRESS.md",progress(s))


def init(root,master,first):
    key(first)
    text=Path(master).read_bytes()
    check(text.strip(),"empty master")
    root.mkdir(parents=True,exist_ok=True)
    check(not any(root.iterdir()),"choose an empty new folder or resume the existing study")
    with (root/"MASTER_PROMPT.md").open("xb") as f:
        f.write(text)
    publish(root,{"schema":1,"created":stamp(),"first":first,"next":first,
                  "master":describe(root/"MASTER_PROMPT.md"),"units":[]})


def verify(root):
    s=json.loads((root/"STATE.json").read_text(encoding="utf-8"))
    check(s["schema"]==1 and describe(file(root,"MASTER_PROMPT.md"))==s["master"],"master changed")
    ids=set()
    seen={"master_prompt.md"}
    wanted=key(s["first"])
    for u in s["units"]:
        check(key(u["id"])==wanted and wanted not in ids and u["status"]=="DONE_VERIFIED"
              and u["files"] and u["check"].strip(),"invalid chain")
        ids.add(wanted)
        wanted=u["next"] if u["next"]=="DONE" else key(u["next"])
        for n,d in u["files"].items():
            check(n.casefold() not in seen and describe(file(root,n))==d,"artifact mismatch "+n)
            seen.add(n.casefold())
    check(wanted==s["next"] and wanted not in ids,"next unit mismatch")
    return s


def commit(root,unit,nxt,files,review):
    s=verify(root)
    check(key(unit)==s["next"] and files and review.strip() and "\n" not in review,"unit or evidence mismatch")
    check(nxt=="DONE" or (key(nxt)!=unit and all(u["id"]!=nxt for u in s["units"])),"cycle")
    seen={"master_prompt.md"}|{n.casefold() for u in s["units"] for n in u["files"]}
    entries={}
    for name in files:
        n=Path(name).as_posix()
        check(n.casefold() not in seen,"immutable file already recorded")
        entries[n]=describe(file(root,n))
        seen.add(n.casefold())
    s["units"].append(dict(id=unit,at=stamp(),status="DONE_VERIFIED",files=entries,check=review,next=nxt))
    s["next"]=nxt
    publish(root,s)
    return s


def bundle(root,target):
    s=verify(root)
    check(not target.exists(),"use a new bundle filename")
    paths=["MASTER_PROMPT.md"]+[n for u in s["units"] for n in u["files"]]
    with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
        z.write(root/"STATE.json","STATE.json")
        z.writestr("PROGRESS.md",progress(s))
        for n in paths:
            z.write(file(root,n),n)
    with zipfile.ZipFile(target) as z:
        check(z.testzip() is None,"bad bundle")
    print("Bundle SHA-256",sha(target))
    return s


@contextmanager
def single_writer(root):
    """Serialize journal commands. Investigate an abandoned lock before removing it."""
    root = root.resolve()
    lock = root.with_name("."+root.name+".journal.lock")
    with lock.open("x", encoding="ascii") as f:
        try:
            f.write(str(os.getpid()))
            f.flush()
            yield
        finally:
            f.close()
            lock.unlink()


def restore(archive, digest, target):
    check(not target.exists() and sha(archive) == digest, "restore target exists or digest mismatch")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp, zipfile.ZipFile(archive) as z:
        base = Path(tmp)
        names = z.namelist()
        check(len(names) == len(set(n.casefold() for n in names)), "duplicate archive paths")
        for name in names:
            p = Path(name)
            check(not p.is_absolute() and ".." not in p.parts and p.as_posix()==name
                  and chr(92) not in name and ":" not in name, "unsafe archive path")
        z.extractall(base)
        s = verify(base)
        expected = {"MASTER_PROMPT.md", "STATE.json", "PROGRESS.md"}
        expected.update(n for u in s["units"] for n in u["files"])
        check(set(names) == expected, "unexpected bundle contents")
        check((base/"PROGRESS.md").read_text(encoding="utf-8")==progress(s), "stale progress")
        base.rename(target)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    a=p.add_subparsers(dest="action",required=True)
    b=a.add_parser("init")
    b.add_argument("master",type=Path)
    b.add_argument("first")
    a.add_parser("status")
    b=a.add_parser("commit")
    b.add_argument("unit")
    b.add_argument("next")
    b.add_argument("files",nargs="+")
    b.add_argument("--check",required=True)
    a.add_parser("bundle").add_argument("target",type=Path)
    b=a.add_parser("restore")
    b.add_argument("archive",type=Path)
    b.add_argument("digest")
    x=p.parse_args()
    with single_writer(x.root):
        execute(x)


def execute(x):
    if x.action=="restore":
        restore(x.archive,x.digest,x.root)
    if x.action=="init":
        init(x.root,x.master,x.first)
    elif x.action=="commit":
        commit(x.root,x.unit,x.next,x.files,x.check)
    elif x.action=="bundle":
        bundle(x.root,x.target)
    s=verify(x.root)
    if x.action=="status":
        if not (x.root/"PROGRESS.md").is_file() or (x.root/"PROGRESS.md").read_text(encoding="utf-8")!=progress(s):
            atomic(x.root,"PROGRESS.md",progress(s))
    print("Verified",len(s["units"]),"units | last",s["units"][-1]["id"] if s["units"] else "none",
          "| next",s["next"])


if __name__=="__main__":
    main()
