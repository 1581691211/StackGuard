"""Apply joint-screen lower bounds to archived Track C v2 data (no new simulations)."""
import csv
import json
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
with (HERE/"bounds.jsonl").open() as f:
    thresholds={r["case"]:r for r in map(json.loads,f)
                if r["kind"]=="summary" and r.get("old_gate") is not None}
assert len(thresholds)==4
assert all(r["status"]=="bracketed" for r in thresholds.values())

csv_path=ROOT/"matlab/simscape/trackc_v2_results/trackc_v2_runs.csv"
with csv_path.open(newline="") as f:
    rows=list(csv.DictReader(f))
assert len(rows)==480
phys={}
counts={"old":Counter(),"new":Counter()}
changed=[]
retained=0
for row in rows:
    if row["method"]=="Physics_Rules":
        k=row["eval_idx"]
        copy={key:value for key,value in row.items() if key!="seed"}
        if k in phys:
            assert phys[k]==copy
            continue
        phys[k]=copy
    retained+=1
    assert row["valid"]=="1"
    fact=thresholds[row["layout"]]
    a=float(row["a_peak_g"])
    failed=row["failed"]=="1"
    old=a>fact["old_gate"]
    new=a>fact["lower"]
    assert old==(row["sg_caught"]=="1")
    for name,rejected in (("old",old),("new",new)):
        counts[name]["tp" if failed and rejected else "fn" if failed
                     else "fp" if rejected else "tn"]+=1
    if old!=new:
        changed.append(dict(seed=row["seed"],method=row["method"],
                            eval_idx=row["eval_idx"],layout=row["layout"],
                            a_peak_g=a,failed=failed,old=old,new=new))
assert retained==384 and len(phys)==24
assert counts["old"]==Counter(tp=86,fp=193,fn=0,tn=105)
print(json.dumps(dict(unique_runs=retained,
                      counts={name:{k:c[k] for k in ("tp","fp","fn","tn")}
                              for name,c in counts.items()},
                      changed=changed),indent=2))
