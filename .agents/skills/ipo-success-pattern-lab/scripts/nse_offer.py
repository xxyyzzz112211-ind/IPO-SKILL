"""Convert official saved NSE JSON to a terms record. No account or internet access."""
import argparse
import json
from pathlib import Path
from mainboard import nse_terms, require

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("summary",type=Path)
    cli.add_argument("detail",type=Path)
    cli.add_argument("symbol")
    args=cli.parse_args()
    rows=json.loads(args.summary.read_text(encoding="utf-8-sig"))
    selected=[r for r in rows if r["symbol"]==args.symbol]
    require(len(selected)==1, "expected one matching issue")
    print(json.dumps(nse_terms(selected[0],json.loads(args.detail.read_text(encoding="utf-8-sig"))),indent=2))
