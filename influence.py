"""Descriptive sensitivity check on a single weighted arithmetic mean."""
from argparse import ArgumentParser
import json
import math
from pathlib import Path

def investigate(rows, omit):
    """Keep relative published weights. Expects effects on one additive scale."""
    if not rows or not omit or isinstance(omit,str):
        raise ValueError("Supply rows and a list of study IDs to omit.")
    observed = {}
    for row in rows:
        k, w, x = row["id"], row["weight_percent"], row["effect"]
        if not isinstance(k,str) or not k.strip() or k in observed:
            raise ValueError("Row IDs must be unique nonempty strings")
        if not all(type(a) in (float,int) and math.isfinite(a) for a in (w,x)) or w<=0:
            raise ValueError("Use finite effects and positive, finite weights")
        observed[k]=(w,x)
    omit=set(omit)
    if not omit < set(observed):
        raise ValueError("Select existing IDs and keep at least one row.")
    if abs(math.fsum(w for w,x in observed.values()) - 100)>0.1:
        raise ValueError("Expected complete weights in percent, within 0.1 of 100.")
    def mean(pairs):
        return math.fsum(w*x for w,x in pairs)/math.fsum(w for w,x in pairs)
    before=mean(list(observed.values()))
    after=mean([v for k,v in observed.items() if k not in omit])
    return dict(omitted=sorted(omit), published_weight_percent=math.fsum(observed[k][0] for k in omit),
                reconstructed=before, remaining=after, shift=after-before,
                interpretation="Approximation with published relative weights held constant. "
                "No refit, uncertainty estimate or test of statistical significance.")

if __name__=="__main__":
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("table",type=Path,help="One additive-scale outcome per JSON file")
    ap.add_argument("--omit",nargs="+",required=True)
    args=ap.parse_args()
    print(json.dumps(investigate(json.loads(args.table.read_text(encoding="utf8")),args.omit),indent=2))
