"""Design-weighted broad-sample summaries, not global prevalence estimates."""
from fractions import Fraction


def summarize(rows):
    """Rows: eligible frame population N, sampled n, known positive, known negative.

    Missing = n - positives - negatives; absence of archive record is unknown.
    Equal quotas can yield unequal sampling probabilities. Bounds are the
    range of the sample-based design-weighted estimate under missing outcomes,
    not population identification bounds or a sampling confidence interval.
    Targeted strata must never be supplied to this function.
    """
    if not rows:
        raise ValueError("no predeclared strata")
    total=0
    lower=Fraction()
    upper=Fraction()
    known=Fraction()
    observed_weighted=Fraction()
    detail=[]
    seen=set()
    for row in rows:
        if set(row)!={"stratum","eligible","sampled","positive","negative","sample"} or row["sample"]!="broad":
            raise ValueError("only broad strata with complete denominator accounting")
        key=row["stratum"]
        if not isinstance(key,(str,int)) or isinstance(key,bool) or key in seen:
            raise ValueError("duplicate or invalid stratum")
        seen.add(key)
        N,n,p,q=(row[k] for k in ("eligible","sampled","positive","negative"))
        if any(type(x) is not int for x in (N,n,p,q)) or not 1<=n<=N or min(p,q)<0 or p+q>n:
            raise ValueError("invalid stratum counts")
        m=n-p-q
        total+=N
        lower+=Fraction(N*p,n)
        upper+=Fraction(N*(p+m),n)
        known+=Fraction(N*(p+q),n)
        if p+q:
            observed_weighted+=Fraction(N*p,n)
        detail.append({**row,"unknown":m,"sample_coverage":(p+q)/n,"inclusion_probability":n/N})
    return {"frame_eligible_units":total,"strata":detail,
            "design_weighted_point_estimate":float(lower/total) if lower==upper else None,
            "design_weighted_sample_missing_bounds":[float(lower/total),float(upper/total)],
            "design_weighted_observation_coverage":float(known/total),
            "observed_weighted_fraction":float(observed_weighted/known) if known else None,
            "interpretation":"Observed-only fraction is conditional, not a population estimate; missing bounds are not confidence intervals."}
