"""Plant each error of log/frozen.txt in a copy of code/ and show that test/test_all.py fails on it.
python3 test/plant_errors.py --code <code folder> --made-up <folder of made-up records>   (writes nothing outside a temp folder)
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

F = "length_effect.py"
PLANTS = [
    ("arms swapped", F, 'df["chatgpt"] = (df["assigned_evaluator"] == "chatgpt").astype(int)',
     'df["chatgpt"] = (df["assigned_evaluator"] == "human").astype(int)'),
    ("a non-completer kept", F, 'if s["sample"]["completers_only"]:', 'if False:'),
    ("a repeated record kept", F, "return order[~is_repeat].sort_index(), order[is_repeat].sort_index()",
     "return order.sort_index(), order[is_repeat].sort_index()"),
    ("length counted in words", F, "        return len(text)\n", "        return len(text.split())\n"),
    ("mean over participants, not captions", F, 'return df.groupby("chatgpt")["length"].mean()',
     'return df.groupby(["chatgpt", "participant_id"])["length"].mean().groupby("chatgpt").mean()'),
    ("practice round kept", F, 'paid = cap[(cap["round"] >= lo) & (cap["round"] <= hi)].copy()',
     'paid = cap[(cap["round"] >= lo - 1) & (cap["round"] <= hi)].copy()'),
    ("clustered by caption, not participant", F, 'cov_kwds={"groups": df["participant_id"]}',
     'cov_kwds={"groups": np.arange(len(df))}'),
]
# Added by the second check: errors in places the seven above do not reach.
PLANTS += [
    ("check: repeat rule keeps the later record", F,
     'is_repeat = key.duplicated(keep="first")', 'is_repeat = key.duplicated(keep="last")'),
    ("check: captions outside 150-400 dropped (the paper keeps them)", F,
     '    kept, dropped = drop_repeats(paid, s)\n',
     '    paid = paid[paid["caption"].str.len().between(150, 400)]\n    kept, dropped = drop_repeats(paid, s)\n'),
    ("check: experienced coded as more than 452 (paper: at least 452)", F,
     'df["experienced"] = (df["approved_submissions"] >= c["experienced_threshold"])',
     'df["experienced"] = (df["approved_submissions"] > c["experienced_threshold"])'),
    ("check: older coded as 35 or more (paper: older than 35)", F,
     'df["older35"] = (df["age"] > c["older_than"])', 'df["older35"] = (df["age"] >= c["older_than"])'),
    ("check: female coded as not Male", F,
     'df["female"] = (df["gender"] == c["female_value"])', 'df["female"] = (df["gender"] != "Male")'),
    ("check: SD base switched to all captions", F,
     'sd = h.std(ddof=1) if s["estimates"]["sd_base"] == "human_arm" else df["length"].std(ddof=1)',
     'sd = df["length"].std(ddof=1)'),
    ("check: fixed effects by round instead of image", F, '" + C(image_id)"', '" + C(round)"'),
    ("check: controls of the wrong participant (participants file shifted by one row)", F,
     '    return cap, par\n',
     '    for c in ["gender", "age", "prior_captioning", "approved_submissions"]:\n'
     '        par[c] = list(par[c].iloc[1:]) + [par[c].iloc[0]]\n    return cap, par\n'),
    ("check: repeat key ignores the participant", F,
     'key = order["participant_id"] + "\\x1f" + order["image_id"]', 'key = order["image_id"]'),
    ("check: repeat key ignores the image", F,
     'key = order["participant_id"] + "\\x1f" + order["image_id"] + "\\x1f"', 'key = order["participant_id"] + "\\x1f"'),
    ("check: Student test in place of the frozen Welch", F,
     'equal_var=(s["estimates"]["ttest"] == "student")', 'equal_var=True'),
    ("check: completion as at least 20 paid records, not all rounds 1 to 20", F,
     'completers = {p for p, r in rounds.items() if needed <= r}',
     'completers = set(paid.groupby("participant_id").size().loc[lambda x: x >= len(needed)].index)'),
]


def run_tests(code, made_up):
    here = os.path.dirname(os.path.abspath(__file__))
    r = subprocess.run([sys.executable, os.path.join(here, "test_all.py"), "--code", code, "--made-up", made_up],
                       capture_output=True, text=True)
    fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
    return r.returncode, fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True)
    ap.add_argument("--made-up", required=True)
    a = ap.parse_args()
    rc, _ = run_tests(a.code, a.made_up)
    print(f"clean code: tests {'pass' if rc == 0 else 'FAIL'}")
    ok = rc == 0
    for name, fname, old, new in PLANTS:
        with tempfile.TemporaryDirectory() as d:
            dst = os.path.join(d, "code")
            shutil.copytree(a.code, dst)
            p = os.path.join(dst, fname)
            src = open(p, encoding="utf-8").read()
            if src.count(old) != 1:
                print(f"PLANT NOT APPLIED  {name}: the line was found {src.count(old)} times")
                ok = False
                continue
            open(p, "w", encoding="utf-8").write(src.replace(old, new))
            rc, fails = run_tests(dst, a.made_up)
            caught = rc != 0
            ok = ok and caught
            print(f"{'caught' if caught else 'NOT CAUGHT'}  {name}: {len(fails)} failing tests"
                  + (f", first: {fails[0][6:]}" if fails else ""))
    print("every planted error fails the tests" if ok else "A PLANTED ERROR PASSED OR THE CLEAN CODE FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
