"""Tests of code/: python3 test/test_all.py --code <code folder> --made-up <folder of made-up records>
Exit 0 when every test passes, 1 otherwise.

A. Hand-made records (written below), with answers worked out by hand.
B. Made-up records from code/make_fake.py: code/ against the plain implementation in test/independent.py.
"""
import argparse
import csv
import importlib.util
import os
import sys
import tempfile
import tomllib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import independent  # noqa: E402

FAILS = []


def check(name, got, want, tol=1e-6):
    ok = abs(got - want) <= tol * max(1.0, abs(want))
    print(f"{'pass' if ok else 'FAIL'}  {name}: got {got:.6f}, want {want:.6f}")
    if not ok:
        FAILS.append(name)


def text(n, words):
    """A text of n characters made of `words` words (letters and single spaces)."""
    base = (n - (words - 1)) // words
    parts = ["w" * base] * words
    parts[-1] = "w" * (n - (words - 1) - base * (words - 1))
    return " ".join(parts)


def hand_records(folder):
    # Two paid rounds (test settings: last_paid_round = 2) and a practice round of 300 characters for everyone.
    # Human:   H1 10, 20   H2 30, 40                     -> caption mean 25, participant means 15 and 35
    # ChatGPT: G1 50, 60   G2 40 and a repeat of 100     -> repeat dropped (same image, same first 30 characters)
    #          G3 70, 80   G4 200 in round 1 only        -> G4 did not complete, dropped
    # ChatGPT caption mean = (50 + 60 + 40 + 70 + 80) / 5 = 60; participant-level mean = (55 + 40 + 75) / 3 = 56.667
    # Difference = 60 - 25 = 35. Kept captions: 4 human, 5 ChatGPT.
    caps = [
        ("H1", 0, "practice.jpg", text(300, 40)), ("H1", 1, "A", text(10, 3)), ("H1", 2, "B", text(20, 2)),
        ("H2", 0, "practice.jpg", text(300, 40)), ("H2", 1, "B", text(30, 6)), ("H2", 2, "A", text(40, 4)),
        ("G1", 0, "practice.jpg", text(300, 40)), ("G1", 1, "A", text(50, 2)), ("G1", 2, "B", text(60, 5)),
        ("G2", 0, "practice.jpg", text(300, 40)), ("G2", 1, "A", "s" * 29 + " " + "t" * 10),
        ("G2", 2, "A", "s" * 29 + " " + "u" * 70),
        ("G3", 0, "practice.jpg", text(300, 40)), ("G3", 1, "B", text(70, 9)), ("G3", 2, "A", text(80, 3)),
        ("G4", 0, "practice.jpg", text(300, 40)), ("G4", 1, "A", text(200, 30)),
    ]
    with open(os.path.join(folder, "captions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["participant_id", "round", "image_id", "caption", "time_seconds", "pasted", "erasures", "submitted_at"])
        for k, (p, r, im, t) in enumerate(caps):
            w.writerow([p, r, im, t, "" if k == 4 else 60, 0, 3, f"2024-11-12T10:{k:02d}:00"])
    with open(os.path.join(folder, "participants.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["participant_id", "assigned_evaluator", "gender", "age", "prior_captioning", "approved_submissions"])
        for p, arm, sex, age, prior, appr in [("H1", "human", "Female", 30, "no", 100), ("H2", "human", "Male", 40, "yes", 900),
                                              ("G1", "chatgpt", "Male", 50, "no", 500), ("G2", "chatgpt", "Female", 25, "yes", 10),
                                              ("G3", "chatgpt", "Female", 36, "no", 452), ("G4", "chatgpt", "Male", 22, "", 5)]:
            w.writerow([p, arm, sex, age, prior, appr])


def edge_records(folder):
    # Added by the second check. Two paid rounds. Edge cases the hand records above do not reach:
    # E1 (human): images A and B, both captions start with the same 30 characters -> not a repeat (different images): 2 kept.
    # E2 (ChatGPT): image A with the same first 30 characters as E1's caption of A -> not a repeat (another person): 2 kept.
    # E3 (human): answers in upper case, exactly 452 approved submissions.
    # E4 (ChatGPT): two records in round 1 and none in round 2 -> did not complete the paid rounds: dropped.
    # Controls (newer 2.5, Table A.3): female = "Female" only; older = age above 35; experienced = at least 452.
    same = "x" * 29 + " "
    caps = [
        ("E1", 1, "A", same + "a" * 20), ("E1", 2, "B", same + "b" * 30),
        ("E2", 1, "A", same + "c" * 40), ("E2", 2, "B", "y" * 80),
        ("E3", 1, "B", "z" * 90), ("E3", 2, "A", "q" * 100),
        ("E4", 1, "A", "r" * 110), ("E4", 1, "B", "s" * 120),
    ]
    with open(os.path.join(folder, "captions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["participant_id", "round", "image_id", "caption", "time_seconds", "pasted", "erasures", "submitted_at"])
        for k, (p, r, im, t) in enumerate(caps):
            w.writerow([p, r, im, t, 60, 0, 3, f"2024-11-12T11:{k:02d}:00"])
    with open(os.path.join(folder, "participants.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["participant_id", "assigned_evaluator", "gender", "age", "prior_captioning", "approved_submissions"])
        for row in [("E1", "human", "Female", 35, "yes", 451), ("E2", "chatgpt", "Non-binary", 36, "no", 452),
                    ("E3", "human", "Male", 60, "YES", 452), ("E4", "chatgpt", "Female", 40, "no", 900)]:
            w.writerow(row)
    # hand answers, by participant: kept captions, female, older35, prior_captioning_task, experienced
    return {"E1": (2, 1, 0, 1, 0), "E2": (2, 0, 1, 0, 1), "E3": (2, 0, 1, 1, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True)
    ap.add_argument("--made-up", required=True)
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("le", os.path.join(a.code, "length_effect.py"))
    le = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(le)
    with open(os.path.join(a.code, "settings.toml"), "rb") as f:
        s = tomllib.load(f)

    # A. hand-made records
    hs = {k: dict(v) for k, v in s.items()}
    hs["sample"]["last_paid_round"] = 2
    with tempfile.TemporaryDirectory() as d:
        hand_records(d)
        cap, par = le.load(d)
        try:
            df, counts = le.prepare(cap, par, hs)
            res = le.estimate(df, hs)
        except BaseException as e:  # a planted error may break the run itself
            print(f"FAIL  hand records: the code stopped ({type(e).__name__}: {e})")
            FAILS.append("hand records run")
            res = None
    if res is not None:
        check("hand: human mean", res["mean_human"], 25.0)
        check("hand: ChatGPT mean", res["mean_chatgpt"], 60.0)
        check("hand: difference", res["difference"], 35.0)
        check("hand: unadjusted OLS = difference", res["ols_unadjusted"], 35.0)
        check("hand: kept captions", res["captions"], 9)
        check("hand: participants", res["participants"], 5)
        check("hand: repeated records dropped", counts["repeated_records_dropped"], 1)
        # added by the second check: the "none" reading drops both records of G2's pair: ChatGPT (50+60+70+80)/4 = 65
        ns = {k: dict(v) for k, v in hs.items()}
        ns["sample"]["repeat_keep"] = "none"
        df2, counts2 = le.prepare(cap, par, ns)
        res2 = le.estimate(df2, ns)
        check("hand, repeat_keep none: ChatGPT mean", res2["mean_chatgpt"], 65.0)
        check("hand, repeat_keep none: records dropped", counts2["repeated_records_dropped"], 2)
    check("length of 'a' + emoji in code points", le.char_length("a\U0001F60A", s), 2)

    # A2. edge records (added by the second check): repeat key, completion, coding of the four controls
    with tempfile.TemporaryDirectory() as d:
        want = edge_records(d)
        cap, par = le.load(d)
        try:
            df, counts = le.prepare(cap, par, hs)
        except BaseException as e:
            print(f"FAIL  edge records: the code stopped ({type(e).__name__}: {e})")
            FAILS.append("edge records run")
            df = None
    if df is not None:
        check("edge: kept captions", len(df), 6)
        check("edge: participants kept", df["participant_id"].nunique(), 3)
        for p, (n, fem, old, prior, exp) in want.items():
            sub = df[df["participant_id"] == p]
            check(f"edge: {p} captions", len(sub), n)
            if len(sub):
                for col, v in (("female", fem), ("older35", old), ("prior_captioning_task", prior), ("experienced", exp)):
                    check(f"edge: {p} {col}", float(sub[col].iloc[0]), v)

    # B. made-up records: code/ against test/independent.py
    cap, par = le.load(a.made_up)
    try:
        df, counts = le.prepare(cap, par, s)
        mine = le.estimate(df, s)
    except BaseException as e:
        print(f"FAIL  made-up records: the code stopped ({type(e).__name__}: {e})")
        FAILS.append("made-up run")
        mine = None
    ref = independent.results(independent.read(a.made_up))
    if mine is not None:
        for k in ("mean_human", "mean_chatgpt", "difference", "ttest_t", "sd_used", "ols_unadjusted",
                  "ols_unadjusted_se", "ols_adjusted", "ols_adjusted_se", "captions", "participants"):
            check(f"made-up: {k}", float(mine[k]), float(ref[k]))
        check("made-up: effect_in_sd = difference / human-arm SD", float(mine["effect_in_sd"]),
              float(ref["difference"]) / float(ref["sd_used"]))
    print(f"\n{len(FAILS)} failed" if FAILS else "\nall passed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
