"""Build a repeatable ZIP and run offline tests and examples from a clean extraction."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents/skills/ipo-success-pattern-lab"
MANIFEST = SKILL/"assets/manifest.json"
VERSION = "2.1.0-dev.1"
ZIP = ROOT/"releases"/f"{SKILL.name}-v{VERSION}.zip"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def contents():
    files = {}
    for name in ("SKILL.md", "agents", "assets", "references", "scripts"):
        p = SKILL/name
        for f in ([p] if p.is_file() else sorted(p.rglob("*"))):
            check(not f.is_symlink(), "unexpected link")
            if f.is_dir() or f == MANIFEST or "__pycache__" in f.parts:
                continue
            check(f.suffix in (".md", ".py", ".json", ".yaml", ".csv"), "unexpected file: "+str(f))
            files[f.relative_to(SKILL).as_posix()] = f.read_bytes()
    return files


def build():
    files = contents()
    manifest = dict(name=SKILL.name,version=VERSION,release_date="2026-12-17",
                    coverage="All files other than assets/manifest.json",
                    files={k:sha(v) for k,v in sorted(files.items())})
    files["assets/manifest.json"] = (json.dumps(manifest,indent=2)+"\n").encode()
    return files


def exercise(files, archive, tmp):
    with zipfile.ZipFile(archive) as z:
        expected = {SKILL.name+"/"+k: v for k,v in files.items()}
        check(sorted(z.namelist()) == sorted(expected) and z.testzip() is None, "unexpected archive")
        for name, data in expected.items():
            check(z.read(name)==data, "content changed: "+name)
        z.extractall(tmp)
    skill = tmp/SKILL.name
    def run(name, *args):
        return subprocess.check_output([sys.executable,"-B","scripts/"+name+".py",*args],
                                       text=True,cwd=skill)
    result = json.loads(run("preflight","--test","--workdir",tmp))
    check(result["offline_ready"] and result["tests"][-1]=="OK", "tests did not pass")
    print(json.dumps(result,indent=2))
    prices=tmp/"out.json"
    run("outcomes","assets/synthetic-prices.json",prices)
    check([r["group"] for r in json.loads(prices.read_text())["outcomes"]]==["BOTH","ONLY20"], "prices")
    check(json.loads(run("financials","metrics","assets/synthetic-financials.json"))["ratios"]["fcf_cr"]==-3,"metrics")
    check(json.loads(run("financials","peers","assets/synthetic-peers.json"))["median"]==0.02,"peers")
    check(len(json.loads(run("patterns","assets/synthetic-flags.json")))==6,"flags")
    check(json.loads(run("filings","assets/synthetic-filings.json"))["delta"][0]["change"]=="10.00","filings")
    print("Verified all five synthetic CLI examples")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build",action="store_true",help="create this version once, otherwise verify")
    args=cli.parse_args()
    files=build()
    with tempfile.TemporaryDirectory(dir=ROOT/"releases") as d:
        tmp=Path(d)
        archive=tmp/ZIP.name if args.build else ZIP
        if args.build:
            check(not ZIP.exists(), "use a fresh version")
            with zipfile.ZipFile(archive,"x") as z:
                for name,content in sorted(files.items()):
                    info=zipfile.ZipInfo(SKILL.name+"/"+name, (2026,12,17,0,0,0))
                    info.external_attr=0o100644<<16
                    z.writestr(info,content,compress_type=zipfile.ZIP_DEFLATED)
        exercise(files,archive,tmp)
        if args.build:
            archive.rename(ZIP)
            MANIFEST.write_bytes(files["assets/manifest.json"])
        check(MANIFEST.read_bytes()==files["assets/manifest.json"], "stale manifest")
    print(sha(ZIP.read_bytes()),ZIP.name)
