"""Can we measure a programme's impact without an experiment?

A real randomised trial gives the true answer. We then hide the trial's control group, replace it
with ordinary survey data, and check which methods get back to the truth.
Run:  python impact.py      (about 2 minutes)
"""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X = ["age", "age2", "educ", "black", "hisp", "marr", "nodegree", "re74", "re75", "u74", "u75"]


def load(p):
    d = pd.read_csv(p).drop(columns=["rownames", "data_id"])
    return d.assign(age2=d.age ** 2, u74=(d.re74 == 0) * 1, u75=(d.re75 == 0) * 1)


def propensity(d):
    """Chance of being in the programme, given background."""
    m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000)).fit(d[X], d.treat)
    return m.predict_proba(d[X])[:, 1]


# Every method estimates the effect ON THE PEOPLE TRAINED, in 1978 dollars.
def naive(d): return d.re78[d.treat == 1].mean() - d.re78[d.treat == 0].mean()
def regression(d):
    c = d[d.treat == 0]; t = d[d.treat == 1]
    return (t.re78 - LinearRegression().fit(c[X], c.re78).predict(t[X])).mean()
def did(d):
    g = d.re78 - d.re75; return g[d.treat == 1].mean() - g[d.treat == 0].mean()
def matching(d):
    c, t = d[d.treat == 0], d[d.treat == 1]; s = StandardScaler().fit(d[X])
    i = NearestNeighbors(n_neighbors=5).fit(s.transform(c[X])).kneighbors(s.transform(t[X]))[1]
    return (t.re78.values - c.re78.values[i].mean(1)).mean()
def weights(d):
    p = np.clip(propensity(d), 0, 0.99); return np.where(d.treat == 1, 1.0, p / (1 - p))
def weighting(d):
    w = weights(d); t = (d.treat == 1).values
    return d.re78[t].mean() - np.average(d.re78[~t], weights=w[~t])
def doubly_robust(d):
    """Weighting plus regression: right if EITHER of the two models is right."""
    w = weights(d); t = (d.treat == 1).values; m = LinearRegression().fit(d[X][~t], d.re78[~t]); r = d.re78 - m.predict(d[X])
    return r[t].mean() - np.average(r[~t], weights=w[~t])
METHODS = {"Simple comparison": naive, "Before-after vs others (DiD)": did, "Regression": regression,
           "Matching (5 nearest)": matching, "Weighting": weighting, "Doubly robust": doubly_robust}


def boot(d, f, n=300):
    rng = np.random.default_rng(0); t, c = d[d.treat == 1], d[d.treat == 0]
    v = [f(pd.concat([t.iloc[rng.integers(0, len(t), len(t))], c.iloc[rng.integers(0, len(c), len(c))]])) for _ in range(n)]
    return np.percentile(v, [2.5, 97.5]).tolist()


def smd(d, w=None):
    """How different are the groups? 0 = identical. Above 0.1 is usually a worry."""
    t = (d.treat == 1).values; w = np.ones(len(d)) if w is None else w; o = {}
    for c in ["age", "educ", "black", "marr", "nodegree", "re74", "re75"]:
        a, b = d[c][t], d[c][~t]; o[c] = float((a.mean() - np.average(b, weights=w[~t])) / np.sqrt((d[c][t].var() + d[c][~t].var()) / 2))
    return o


def main():
    trial, cps = load("data/nsw.csv"), load("data/cps.csv"); trained = trial[trial.treat == 1]
    obs = pd.concat([trained, cps], ignore_index=True)
    R = {"trained": len(trained), "trial_control": int((trial.treat == 0).sum()), "survey_people": len(cps),
         "truth": {"effect": naive(trial), "ci95": boot(trial, naive, 2000)}, "observational": {}}
    for n, f in METHODS.items(): R["observational"][n] = {"effect": f(obs), "ci95": boot(obs, f)}
    w = weights(obs); t = (obs.treat == 1).values
    R["effective_comparison_people"] = float(w[~t].sum() ** 2 / (w[~t] ** 2).sum())
    R["difference_before"] = smd(obs); R["difference_after_weighting"] = smd(obs, w)
    # Placebo test: 1975 is the pre-programme year, so the "effect" on 1975 earnings should be zero.
    global X; keep = X; X = [c for c in X if c not in ("re75", "u75")]
    fake = obs.assign(re78=obs.re75)
    R["placebo_on_1975"] = {n: {"effect": METHODS[n](fake), "ci95": boot(fake, METHODS[n])} for n in ("Simple comparison", "Regression", "Matching (5 nearest)", "Weighting", "Doubly robust")}
    X = keep
    json.dump(R, open("results.json", "w"), indent=2); print(json.dumps(R, indent=1))

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
    fig, ax = plt.subplots(figsize=(8, 4.2)); tr = R["truth"]; rows = [("Randomised trial (truth)", tr)] + list(R["observational"].items())
    ax.axvspan(*tr["ci95"], color="#dbeafe", zorder=0); ax.axvline(0, color="#9aa3ad", lw=1)
    for i, (n, v) in enumerate(rows[::-1]):
        c = "#2563a8" if "truth" in n else "#334155"; ax.plot(v["ci95"], [i, i], color=c, lw=2); ax.plot(v["effect"], i, "o", color=c); ax.text(v["ci95"][1] + 200, i, f"{'-' if v['effect'] < 0 else ''}${abs(v['effect']):,.0f}", va="center")
    ax.set_yticks(range(len(rows)), [r[0] for r in rows[::-1]]); ax.set_xlim(-10000, 6500)
    ax.set(xlabel="Estimated effect of training on 1978 earnings ($)", title="Shaded band = the true effect's likely range"); fig.tight_layout(); fig.savefig("figures/estimates.png"); plt.close(fig)


if __name__ == "__main__":
    main()
