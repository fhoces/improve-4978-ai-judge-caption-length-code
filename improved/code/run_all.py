"""Run everything: python3 code/run_all.py <inputs folder> [--settings <file>] [--out <folder>]

The inputs folder holds captions.csv and participants.csv (the experiment records). The authors' records are private;
code/make_fake.py writes made-up records with the same layout, and every number from them means nothing.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import length_effect as le  # noqa: E402


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--settings", default=os.path.join(here, "settings.toml"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(here), "out"))
    a = ap.parse_args()
    if not os.path.isdir(a.inputs):
        sys.exit(f"STOP: inputs folder not found: {a.inputs}")
    s = le.load_settings(a.settings)
    cap, par = le.load(a.inputs)
    df, counts = le.prepare(cap, par, s)
    res = le.estimate(df, s)
    os.makedirs(a.out, exist_ok=True)
    made_up = os.path.exists(os.path.join(a.inputs, "MADE-UP.txt"))
    with open(os.path.join(a.out, "results.tsv"), "w") as f:
        f.write("quantity\tvalue\n")
        if made_up:
            f.write("note\tmade-up records: these numbers mean nothing\n")
        for k, v in res.items():
            f.write(f"{k}\t{v:.6f}\n" if isinstance(v, float) else f"{k}\t{v}\n")
    with open(os.path.join(a.out, "sample.tsv"), "w") as f:
        f.write("count\tvalue\n")
        for k, v in counts.items():
            f.write(f"{k}\t{v}\n")
    checks = [
        ("unadjusted OLS coefficient equals the difference of caption means (mean_level captions only)",
         res["ols_unadjusted"], res["difference"],
         abs(res["ols_unadjusted"] - res["difference"]) < 1e-9 or s["estimates"]["mean_level"] != "captions"),
        ("captions by arm add up to all captions", counts["captions_human"] + counts["captions_chatgpt"],
         counts["captions"], counts["captions_human"] + counts["captions_chatgpt"] == counts["captions"]),
        ("no participant has more captions than paid rounds",
         int(df.groupby("participant_id").size().max()),
         s["sample"]["last_paid_round"] - s["sample"]["first_paid_round"] + 1,
         df.groupby("participant_id").size().max() <= s["sample"]["last_paid_round"] - s["sample"]["first_paid_round"] + 1),
        ("every kept caption has a length", int(df["length"].notna().sum()), len(df), bool(df["length"].notna().all())),
        ("each participant in one arm only", int(df.groupby("participant_id")["chatgpt"].nunique().max()), 1,
         df.groupby("participant_id")["chatgpt"].nunique().max() == 1),
    ]
    with open(os.path.join(a.out, "checks.txt"), "w") as f:
        if made_up:
            f.write("Made-up records: these checks test the code, not the paper.\n")
        for name, x, y, ok in checks:
            f.write(f"{'passed' if ok else 'FAILED'}\t{name}\t{x}\t{y}\n")
    print(open(os.path.join(a.out, "results.tsv")).read())
    print(open(os.path.join(a.out, "checks.txt")).read())
    if not all(c[3] for c in checks):
        sys.exit("STOP: a check failed, see out/checks.txt")


if __name__ == "__main__":
    main()
