"""Battery Test Insights: analysis-only example for synthetic telemetry."""
import argparse
import csv
import json
import math
import random
from pathlib import Path
from collections import defaultdict

FIELDS=("run_id","elapsed_s","voltage_v","current_a","temperature_c")

def generate(path, seed=21, runs=3, samples=60):
    """Produce deterministic fictional telemetry, not a real battery test protocol."""
    if runs<1 or samples<2: raise ValueError("at least one run and two samples")
    rng=random.Random(seed)
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader()
        for run in range(runs):
            for i in range(samples):
                elapsed=i*3+(15 if run==1 and i>=30 else 0)
                w.writerow(dict(run_id=f"SIM-{run+1:02d}",elapsed_s=elapsed,
                    voltage_v=round(3.6-i*.003+rng.uniform(-.01,.01),5),
                    current_a=round(1.1+.12*math.sin(i/5)+rng.uniform(-.02,.02),5),
                    temperature_c=round(22+i*.015+rng.uniform(-.1,.1),4)))

def summarize(path, gap_s=10.0):
    """Compute descriptive telemetry metrics and data gaps; no safety judgment."""
    if gap_s<=0: raise ValueError("gap threshold must be positive")
    runs=defaultdict(list); invalid=0
    with open(path,newline="",encoding="utf-8-sig") as f:
        r=csv.DictReader(f)
        if not set(FIELDS).issubset(r.fieldnames or []):raise ValueError("missing CSV columns")
        for line in r:
            try:
                key=line["run_id"].strip()
                vals=tuple(float(line[k]) for k in FIELDS[1:])
                if not key or vals[0]<0 or not all(math.isfinite(x) for x in vals): raise ValueError
                runs[key].append(vals)
            except (ValueError,TypeError,AttributeError): invalid+=1
    results=[]
    for key,points in sorted(runs.items()):
        by_time={};dups=0
        for x in points:
            if x[0] in by_time:dups+=1;continue
            by_time[x[0]]=x
        pts=sorted(by_time.values())
        seconds=0.;wh=0.;ah=0.;gaps=0
        for a,b in zip(pts,pts[1:]):
            dt=b[0]-a[0]
            if dt>gap_s:gaps+=1;continue
            seconds+=dt
            ah+=(a[2]+b[2])*dt/7200
            wh+=(a[1]*a[2]+b[1]*b[2])*dt/7200
        span=pts[-1][0]-pts[0][0]
        results.append(dict(run_id=key,samples=len(pts),duplicate_timestamps=dups,gaps=gaps,duration_s=round(span,3),
                            integrated_s=round(seconds,3),coverage_pct=round(seconds/span*100,2) if span else None,
                            signed_ah=round(ah,6),signed_wh=round(wh,6),
                            voltage_min_v=round(min(p[1] for p in pts),5),voltage_max_v=round(max(p[1] for p in pts),5),
                            temperature_min_c=round(min(p[3] for p in pts),4),temperature_max_c=round(max(p[3] for p in pts),4)))
    return {"context":"Analysis-only demo; no safety or product acceptance inference.", "invalid_rows":invalid, "gap_threshold_s":gap_s,"runs":results}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    g=sub.add_parser("generate");g.add_argument("csv");g.add_argument("--seed",type=int,default=21)
    s=sub.add_parser("summarize");s.add_argument("csv");s.add_argument("--gap-s",type=float,default=10);s.add_argument("--output")
    args=p.parse_args()
    if args.command=="generate":generate(args.csv,args.seed)
    else:
        output=json.dumps(summarize(args.csv,args.gap_s),indent=2)
        if args.output:Path(args.output).write_text(output+"\n",encoding="utf-8")
        print(output)
if __name__=="__main__":main()
