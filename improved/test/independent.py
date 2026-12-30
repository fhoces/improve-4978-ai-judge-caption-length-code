"""A second, plain implementation of the steps in log/frozen.txt, written apart from code/ (csv module and numpy only).
Default switches only: paid rounds 1 to 20, completers, repeats by a 30-character prefix keeping the earlier round,
length in code points, caption-level means, Welch test, CR1 clustered by participant."""
import csv
import math

import numpy as np

PREFIX = 30


def read(folder, last_round=20):
    with open(f"{folder}/participants.csv", encoding="utf-8", newline="") as f:
        people = {r["participant_id"]: r for r in csv.DictReader(f)}
    with open(f"{folder}/captions.csv", encoding="utf-8", newline="") as f:
        recs = [r for r in csv.DictReader(f)]
    paid = [r for r in recs if 1 <= int(r["round"]) <= last_round]
    rounds = {}
    for r in paid:
        rounds.setdefault(r["participant_id"], set()).add(int(r["round"]))
    done = {p for p, rs in rounds.items() if len(rs) == last_round}
    paid = [r for r in paid if r["participant_id"] in done]
    paid.sort(key=lambda r: (r["participant_id"], int(r["round"]), r["submitted_at"]))
    seen, kept = set(), []
    for r in paid:
        key = (r["participant_id"], r["image_id"], r["caption"][:PREFIX])
        if key in seen:
            continue
        seen.add(key)
        kept.append(r)
    rows = []
    for r in kept:
        p = people[r["participant_id"]]
        rows.append({
            "pid": r["participant_id"], "image": r["image_id"], "len": len(r["caption"]),
            "g": 1 if p["assigned_evaluator"] == "chatgpt" else 0,
            "female": 1 if p["gender"] == "Female" else 0,
            "older": 1 if p["age"] != "" and float(p["age"]) > 35 else 0,
            "prior": 1 if p["prior_captioning"].lower() == "yes" else 0,
            "exper": 1 if p["approved_submissions"] != "" and float(p["approved_submissions"]) >= 452 else 0,
        })
    return rows


def cr1(X, y, groups):
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    b = xtx_inv @ X.T @ y
    e = y - X @ b
    meat = np.zeros((k, k))
    ids = {}
    for i, g in enumerate(groups):
        ids.setdefault(g, []).append(i)
    for idx in ids.values():
        s = X[idx].T @ e[idx]
        meat += np.outer(s, s)
    G = len(ids)
    c = G / (G - 1) * (n - 1) / (n - k)
    V = c * xtx_inv @ meat @ xtx_inv
    return b[1], math.sqrt(V[1, 1])


def results(rows):
    h = [r["len"] for r in rows if r["g"] == 0]
    g = [r["len"] for r in rows if r["g"] == 1]
    mh, mg = sum(h) / len(h), sum(g) / len(g)
    vh = sum((x - mh) ** 2 for x in h) / (len(h) - 1)
    vg = sum((x - mg) ** 2 for x in g) / (len(g) - 1)
    welch_t = (mg - mh) / math.sqrt(vh / len(h) + vg / len(g))
    y = np.array([r["len"] for r in rows], float)
    pids = [r["pid"] for r in rows]
    X0 = np.column_stack([np.ones(len(rows)), [r["g"] for r in rows]])
    b0, se0 = cr1(X0, y, pids)
    images = sorted({r["image"] for r in rows})
    dummies = [[1.0 if r["image"] == im else 0.0 for im in images[1:]] for r in rows]
    X1 = np.column_stack([np.ones(len(rows)), [r["g"] for r in rows], [r["female"] for r in rows],
                          [r["older"] for r in rows], [r["prior"] for r in rows], [r["exper"] for r in rows],
                          np.array(dummies)])
    b1, se1 = cr1(X1, y, pids)
    return {"mean_human": mh, "mean_chatgpt": mg, "difference": mg - mh, "ttest_t": welch_t,
            "sd_used": math.sqrt(vh), "ols_unadjusted": b0, "ols_unadjusted_se": se0,
            "ols_adjusted": b1, "ols_adjusted_se": se1, "captions": len(rows),
            "participants": len({r["pid"] for r in rows})}
