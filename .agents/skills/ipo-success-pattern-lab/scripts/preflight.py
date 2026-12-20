"""Verify the shipped manifest and report optional local facilities. No network traffic."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import re
import subprocess


def audit(root):
    errors=[]
    manifest=json.loads((root/"assets"/"manifest.json").read_text(encoding="utf-8"))
    if sys.version_info<(3,10):
        errors.append("Requires Python 3.10+")
    if not manifest["files"] or not {"SKILL.md","scripts/selftest.py","scripts/outcomes.py",
            "scripts/checkpoint.py","scripts/financials.py","scripts/patterns.py",
            "scripts/universe.py","scripts/filings.py","scripts/source_audit.py",
            "scripts/test_build.py","scripts/validation.py","scripts/mainboard.py","scripts/test_mainboard.py","scripts/nse_offer.py","scripts/verdicts.py","scripts/test_verdicts.py"}<=set(manifest["files"]):
        errors.append("incomplete manifest")
    for name,digest in manifest["files"].items():
        p=root/name
        if p.is_symlink() or not p.resolve().is_relative_to(root) or not p.is_file():
            errors.append("missing or invalid file "+name)
        elif hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            errors.append("changed file "+name)
    skill=(root/"SKILL.md").read_text(encoding="utf-8")
    if len(skill.encode("utf-8"))>32000 or not skill.startswith("---\nname: ipo-success-pattern-lab\n"):
        errors.append("metadata or skill size")
    for name in re.findall(r"\]\(([^)]+)\)",skill):
        if not (root/name).is_file():
            errors.append("missing routed reference "+name)
    return {"package_version":manifest["version"],"python":sys.version.split()[0],"verified_files":len(manifest["files"])-sum(
            e.startswith(("changed file","missing or invalid file")) for e in errors),
            "errors":errors,"optional_tools":{k:bool(shutil.which(k) or (k=="libreoffice" and shutil.which("soffice"))) for k in ("pdftotext","tesseract","libreoffice")},
            "network_checked":False,"persistence_checked":False,"empirical_model_included":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    p.add_argument("--workdir",type=Path,help="existing project folder for a disk usage check")
    args=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    report=audit(root)
    if args.workdir:
        report["free_GB"]=round(shutil.disk_usage(args.workdir).free/1e9,2)
    if args.test and not report["errors"]:
        run=subprocess.run([sys.executable,"-B","-m","unittest","selftest","test_build","test_mainboard","test_verdicts"],
                           cwd=root/"scripts",
                           text=True,capture_output=True)
        report["tests"]=run.stderr.strip().splitlines()[-3:]
        if run.returncode:
            report["errors"].append("test failure")
            print(run.stderr,file=sys.stderr)
    report["offline_ready"]=not report["errors"]
    print(json.dumps(report,indent=2))
    return 0 if report["offline_ready"] else 1


if __name__=="__main__":
    raise SystemExit(main())
