"""Battery Test Insights: analysis-only example for synthetic telemetry."""
import argparse
import csv
import json
import math
import random
from pathlib import Path
from collections import defaultdict
from html import escape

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

def split_integral(x, y, dt):
    """Positive and negative magnitudes of linear endpoint interpolation."""
    if x >= 0 and y >= 0: return (x+y)*dt/7200, 0.
    if x <= 0 and y <= 0: return 0., -(x+y)*dt/7200
    left=dt*abs(x)/(abs(x)+abs(y)); right=dt-left
    if x>0: return x*left/7200, -y*right/7200
    return y*right/7200, -x*left/7200

def summarize(path, gap_s=10.0):
    """Compute descriptive telemetry metrics and data gaps; no safety judgment."""
    if not math.isfinite(gap_s) or gap_s<=0: raise ValueError("gap threshold must be finite and positive")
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
        pa=na=pw=nw=0.; excluded=[]
        for a,b in zip(pts,pts[1:]):
            dt=b[0]-a[0]
            if dt>gap_s:
                gaps+=1;excluded.append({"start_s":a[0],"end_s":b[0],"duration_s":dt});continue
            seconds+=dt
            ah+=(a[2]+b[2])*dt/7200
            wh+=(a[1]*a[2]+b[1]*b[2])*dt/7200
            p,n=split_integral(a[2],b[2],dt);pa+=p;na+=n
            p,n=split_integral(a[1]*a[2],b[1]*b[2],dt);pw+=p;nw+=n
        span=pts[-1][0]-pts[0][0]
        results.append(dict(run_id=key,samples=len(pts),duplicate_timestamps=dups,gaps=gaps,duration_s=round(span,3),
                            integrated_s=round(seconds,3),coverage_pct=round(seconds/span*100,2) if span else None,
                            signed_ah=round(ah,6),signed_wh=round(wh,6),
                            positive_ah=round(pa,6),negative_ah=round(na,6),positive_wh=round(pw,6),negative_wh=round(nw,6),excluded_intervals=excluded,
                            voltage_min_v=round(min(p[1] for p in pts),5),voltage_max_v=round(max(p[1] for p in pts),5),
                            temperature_min_c=round(min(p[3] for p in pts),4),temperature_max_c=round(max(p[3] for p in pts),4)))
    return {"context":"Analysis-only demo; no safety or product acceptance inference.", "invalid_rows":invalid, "gap_threshold_s":gap_s,"runs":results}

def render(report, path):
    rows=[]
    for run in report["runs"]:
        pct=run["coverage_pct"]; bar="" if pct is None else f'<div class="track"><i style="width:{pct}%"></i></div>'
        rows.append(f'<tr><th>{escape(run["run_id"])}</th><td>{run["samples"]}</td><td>{run["gaps"]}</td><td>{pct if pct is not None else "N/A"}{bar}</td><td>{run["signed_ah"]:.6f}</td><td>{run["signed_wh"]:.6f}</td><td>{run["positive_ah"]:.6f} / {run["negative_ah"]:.6f}</td></tr>')
    gaps=[f'<li>{escape(r["run_id"])}: {g["start_s"]}–{g["end_s"]} s ({g["duration_s"]} s)</li>' for r in report["runs"] for g in r["excluded_intervals"]]
    html='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Battery Test Insights</title><style>body{font:16px system-ui;margin:auto;padding:24px;max-width:1100px;background:#f4f6f1;color:#173225}table{border-collapse:collapse;width:100%;background:white}td,th{padding:12px;text-align:left;border-bottom:1px solid #d5dfd5}.scroll{overflow:auto}.track{height:8px;background:#e1e9df}.track i{display:block;background:#54845c;height:8px}.note{padding:16px;background:#ffecc9}</style><h1>Battery Test Insights</h1><p class="note">Descriptive analysis only. Sample fixtures are fictional; reports from real authorized inputs are private.</p>'
    html+=f'<p>Missing-data interval threshold: {report["gap_threshold_s"]} s · Invalid rows: {report["invalid_rows"]}</p><div class="scroll"><table><thead><tr><th>Run</th><th>Samples</th><th>Gaps</th><th>Coverage %</th><th>Signed Ah</th><th>Signed Wh</th><th>Positive / negative Ah</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div><h2>Excluded intervals</h2><ul>{"".join(gaps) or "<li>None</li>"}</ul></html>'
    Path(path).write_text(html,encoding="utf-8")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    g=sub.add_parser("generate");g.add_argument("csv");g.add_argument("--seed",type=int,default=21)
    s=sub.add_parser("summarize");s.add_argument("csv");s.add_argument("--gap-s",type=float,default=10);s.add_argument("--output");s.add_argument("--report",help="Write an offline HTML report")
    args=p.parse_args()
    if args.command=="generate":generate(args.csv,args.seed)
    else:
        report=summarize(args.csv,args.gap_s)
        output=json.dumps(report,indent=2)
        if args.report:render(report,args.report)
        if args.output:Path(args.output).write_text(output+"\n",encoding="utf-8")
        print(output)
if __name__=="__main__":main()
