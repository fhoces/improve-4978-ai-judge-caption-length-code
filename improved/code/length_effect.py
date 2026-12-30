"""Caption length by announced evaluator, from the experiment records as the paper describes them.

Steps (log/frozen.txt): paid rounds only; completers only; repeated image/text-prefix records dropped; length in characters;
mean by arm over captions; two-sided test of means; OLS of length on the ChatGPT indicator with participant-clustered
standard errors, without and with image fixed effects and four background controls; effect in standard deviations.
"""
import os
import sys
import tomllib

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

CAPTION_COLS = ["participant_id", "round", "image_id", "caption", "time_seconds", "pasted", "erasures", "submitted_at"]
PARTICIPANT_COLS = ["participant_id", "assigned_evaluator", "gender", "age", "prior_captioning", "approved_submissions"]
ARMS = {"human", "chatgpt"}


def load_settings(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


def load(folder):
    paths = {name: os.path.join(folder, name + ".csv") for name in ("captions", "participants")}
    for name, p in paths.items():
        if not os.path.exists(p):
            sys.exit(f"STOP: input file missing: {name}.csv in {folder}")
    cap = pd.read_csv(paths["captions"], dtype={"participant_id": str, "image_id": str, "caption": str},
                      keep_default_na=False, na_values={"time_seconds": [""], "erasures": [""]})
    par = pd.read_csv(paths["participants"], dtype={"participant_id": str, "assigned_evaluator": str, "gender": str,
                                                     "prior_captioning": str}, keep_default_na=False,
                      na_values={"age": [""], "approved_submissions": [""]})
    for name, df, cols in (("captions", cap, CAPTION_COLS), ("participants", par, PARTICIPANT_COLS)):
        missing = [c for c in cols if c not in df.columns]
        if missing:
            sys.exit(f"STOP: {name}.csv lacks columns {missing}")
    bad = set(par["assigned_evaluator"]) - ARMS
    if bad:
        sys.exit(f"STOP: unexpected evaluator labels {sorted(bad)}")
    if par["participant_id"].duplicated().any():
        sys.exit("STOP: a participant appears twice in participants.csv")
    return cap, par


def char_length(text, s):
    if s["length"]["strip_whitespace"]:
        text = text.strip()
    unit = s["length"]["length_unit"]
    if unit == "codepoints":
        return len(text)
    if unit == "utf16":
        return len(text.encode("utf-16-le")) // 2
    sys.exit(f"STOP: unknown length_unit {unit}")


def drop_repeats(paid, s):
    """Within a participant, a record whose image was already shown in an earlier paid round and whose caption starts with
    the same first P characters is a repeat. Returns the kept records and the dropped ones."""
    p = s["sample"]["repeat_prefix_chars"]
    order = paid.sort_values(["participant_id", "round", "submitted_at"], kind="mergesort")
    if s["sample"]["repeat_keep"] == "last":
        order = order.iloc[::-1]
    key = order["participant_id"] + "\x1f" + order["image_id"] + "\x1f" + order["caption"].str[:p]
    if s["sample"]["repeat_keep"] == "none":  # neither record of a repeated pair is kept
        is_repeat = key.duplicated(keep=False)
    else:
        is_repeat = key.duplicated(keep="first")
    return order[~is_repeat].sort_index(), order[is_repeat].sort_index()


def prepare(cap, par, s):
    """Return the caption-level analysis frame and a dict of counts for out/sample.tsv."""
    lo, hi = s["sample"]["first_paid_round"], s["sample"]["last_paid_round"]
    counts = {"records": len(cap)}
    paid = cap[(cap["round"] >= lo) & (cap["round"] <= hi)].copy()
    counts["paid_records"] = len(paid)
    needed = set(range(lo, hi + 1))
    rounds = paid.groupby("participant_id")["round"].agg(set)
    completers = {p for p, r in rounds.items() if needed <= r}
    counts["participants_in_records"] = int(rounds.size)
    counts["completers"] = len(completers)
    if s["sample"]["completers_only"]:
        paid = paid[paid["participant_id"].isin(completers)]
    kept, dropped = drop_repeats(paid, s)
    counts["repeated_records_dropped"] = len(dropped)
    df = kept.merge(par, on="participant_id", how="left", validate="many_to_one", indicator=True)
    if (df["_merge"] != "both").any():
        sys.exit("STOP: caption records of a participant missing from participants.csv")
    df = df.drop(columns="_merge")
    df["length"] = [char_length(t, s) for t in df["caption"]]
    df["chatgpt"] = (df["assigned_evaluator"] == "chatgpt").astype(int)
    c = s["controls"]
    df["female"] = (df["gender"] == c["female_value"]).astype(int)
    df["older35"] = (df["age"] > c["older_than"]).astype(int)
    df["prior_captioning_task"] = (df["prior_captioning"].str.lower() == c["prior_captioning_yes"]).astype(int)
    df["experienced"] = (df["approved_submissions"] >= c["experienced_threshold"]).astype(int)
    for arm in ("human", "chatgpt"):
        sub = df[df["assigned_evaluator"] == arm]
        counts[f"participants_{arm}"] = int(sub["participant_id"].nunique())
        counts[f"captions_{arm}"] = len(sub)
    counts["captions"] = len(df)
    return df, counts


def arm_means(df, s):
    level = s["estimates"]["mean_level"]
    if level == "captions":
        return df.groupby("chatgpt")["length"].mean()
    if level == "participants":
        return df.groupby(["chatgpt", "participant_id"])["length"].mean().groupby("chatgpt").mean()
    sys.exit(f"STOP: unknown mean_level {level}")


def clustered_ols(formula, df):
    fit = smf.ols(formula, data=df).fit(cov_type="cluster", cov_kwds={"groups": df["participant_id"]})
    return fit.params["chatgpt"], fit.bse["chatgpt"], fit.pvalues["chatgpt"]


def estimate(df, s):
    m = arm_means(df, s)
    h = df.loc[df["chatgpt"] == 0, "length"]
    g = df.loc[df["chatgpt"] == 1, "length"]
    t = stats.ttest_ind(g, h, equal_var=(s["estimates"]["ttest"] == "student"))
    sd = h.std(ddof=1) if s["estimates"]["sd_base"] == "human_arm" else df["length"].std(ddof=1)
    b0, se0, p0 = clustered_ols("length ~ chatgpt", df)
    b1, se1, p1 = clustered_ols("length ~ chatgpt + female + older35 + prior_captioning_task + experienced"
                                " + C(image_id)", df)
    diff = m.loc[1] - m.loc[0]
    return {
        "mean_human": m.loc[0], "mean_chatgpt": m.loc[1], "difference": diff,
        "ttest_t": t.statistic, "ttest_p": t.pvalue,
        "sd_used": sd, "effect_in_sd": diff / sd,
        "ols_unadjusted": b0, "ols_unadjusted_se": se0, "ols_unadjusted_p": p0,
        "ols_adjusted": b1, "ols_adjusted_se": se1, "ols_adjusted_p": p1,
        "captions": len(df), "participants": df["participant_id"].nunique(),
    }
