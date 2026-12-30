"""Write MADE-UP experiment records with the layout code/run_all.py expects: python3 code/make_fake.py <out folder> [--seed N]

Design sizes follow the paper's description (103 human and 105 ChatGPT participants, a practice round and 20 paid rounds,
four repeated image/text-prefix records in the ChatGPT arm, a few blank times). Everything else is invented: the spread of
lengths, the gap between arms and the background answers are arbitrary numbers of ours, not results of the paper.
A few participants who stopped early are added so that the completion rule has something to remove.
"""
import argparse
import csv
import os
from datetime import datetime, timedelta

import numpy as np

WORDS = ("a man woman child children dog cat street market vendor oranges skateboard kids park bench table kitchen bright "
         "sunny morning busy crowd colorful wooden old young smiling holding standing near behind beside small large red "
         "blue green yellow white black building window light shadow background foreground carefully quickly laughing "
         "walking sitting basket fruit bicycle bus sign tree grass water river bridge city scene daily life people "
         "together while looking toward camera fresh juice squeezing stall umbrella jacket hat shirt the of and with in on "
         "at to from under over is are appears seems").split()
SPECIAL = ["it\u2019s", "caf\u00e9", "\u201cfresh\u201d", "na\u00efve", "\u2013", "\U0001F60A"]


BY_LENGTH = {}
for _w in WORDS:
    BY_LENGTH.setdefault(len(_w), []).append(_w)


def caption_of_length(rng, n):
    """A caption of exactly n characters (code points): random words, then one word that fills the rest, then a full stop."""
    words = [WORDS[rng.integers(len(WORDS))]]
    length = len(words[0])
    while n - 1 - length > 12:
        w = SPECIAL[rng.integers(len(SPECIAL))] if rng.random() < 0.01 else WORDS[rng.integers(len(WORDS))]
        words.append(w)
        length += len(w) + 1
    rest = n - 1 - length
    if rest == 1:
        words[-1] += "s"
    elif rest >= 2:
        pool = BY_LENGTH.get(rest - 1) or ["w" * (rest - 1)]
        words.append(pool[rng.integers(len(pool))])
    text = " ".join(words)
    return text[0].upper() + text[1:] + "."


def pid(rng):
    return "".join(rng.choice(list("0123456789abcdef"), 24))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=20241108)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    os.makedirs(a.out, exist_ok=True)
    images = [f"image_{k:02d}.jpg" for k in range(1, 21)]
    arms = ["human"] * 103 + ["chatgpt"] * 105 + list(rng.choice(["human", "chatgpt"], 5))
    stop_round = [20] * 208 + list(rng.integers(3, 16, 5))
    order = rng.permutation(len(arms))
    arms = [arms[i] for i in order]
    stop_round = [stop_round[i] for i in order]
    # Invented parameters (not the paper's): base length, spread across people and captions, gap between arms.
    base, sd_person, sd_caption, gap = 262.0, 38.0, 52.0, 13.0
    people, rows = [], []
    t0 = datetime(2024, 11, 12, 9, 0, 0)
    for i, (arm, last) in enumerate(zip(arms, stop_round)):
        p = pid(rng)
        done = last == 20
        people.append({
            "participant_id": p, "assigned_evaluator": arm,
            "gender": rng.choice(["Female", "Male", "Non-binary"], p=[0.41, 0.57, 0.02]),
            "age": int(rng.integers(19, 72)),
            "prior_captioning": (rng.choice(["yes", "no"], p=[0.25, 0.75]) if done else ""),
            "approved_submissions": int(rng.lognormal(6.1, 1.1)),
        })
        u = rng.normal(0, sd_person)
        start = t0 + timedelta(minutes=int(rng.integers(0, 60 * 24 * 6)))
        seq = ["practice.jpg"] + list(rng.permutation(images))
        clock = start
        for r in range(0, last + 1):
            target = base + u + (gap if arm == "chatgpt" else 0.0) + rng.normal(0, sd_caption)
            n = int(round(np.clip(target, 150, 400)))
            if rng.random() < 0.002:
                n = int(rng.choice([137, 141, 403, 405, 409]))
            secs = float(np.clip(rng.lognormal(4.4, 0.45), 12, 900))
            clock += timedelta(seconds=secs + 5)
            rows.append({"participant_id": p, "round": r, "image_id": seq[r], "caption": caption_of_length(rng, n),
                         "time_seconds": round(secs, 1), "pasted": int(rng.random() < (0.2 if arm == "chatgpt" else 0.1)),
                         "erasures": int(rng.poisson(25)), "submitted_at": clock.isoformat(timespec="seconds")})
    # Four repeated image/text-prefix records in the ChatGPT arm: a later paid round shows an image already captioned
    # and the text begins as the earlier caption did. The round's own image is then missing for that participant.
    gpt = [pp["participant_id"] for pp, last in zip(people, stop_round) if pp["assigned_evaluator"] == "chatgpt" and last == 20]
    chosen = list(rng.choice(gpt, 3, replace=False))
    chosen.append(chosen[0])
    used = set()
    for p in chosen:
        mine = [row for row in rows if row["participant_id"] == p and row["round"] >= 1]
        while True:
            r_early, r_late = sorted(rng.choice(range(1, 21), 2, replace=False))
            if (p, r_late) not in used and (p, r_early) not in used:
                break
        used.update({(p, r_late), (p, r_early)})
        early = next(row for row in mine if row["round"] == r_early)
        late = next(row for row in mine if row["round"] == r_late)
        late["image_id"] = early["image_id"]
        tail = caption_of_length(rng, int(rng.integers(150, 380)))
        late["caption"] = (early["caption"][:45] + " " + tail)[:400]
    # Blank times: 4 in the human arm and 8 in the ChatGPT arm, among completers' paid records.
    arm_of = {pp["participant_id"]: pp["assigned_evaluator"] for pp in people}
    done_ids = {pp["participant_id"] for pp, last in zip(people, stop_round) if last == 20}
    for arm, k in (("human", 4), ("chatgpt", 8)):
        idx = [j for j, row in enumerate(rows) if arm_of[row["participant_id"]] == arm and row["round"] >= 1
               and row["participant_id"] in done_ids]
        for j in rng.choice(idx, k, replace=False):
            rows[j]["time_seconds"] = ""
    with open(os.path.join(a.out, "captions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(a.out, "participants.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(people[0]))
        w.writeheader()
        w.writerows(people)
    with open(os.path.join(a.out, "MADE-UP.txt"), "w") as f:
        f.write(f"Made-up records from code/make_fake.py, seed {a.seed}. Not the authors' data. Numbers from them mean nothing.\n")
    print(f"wrote {len(rows)} caption records and {len(people)} participants to {a.out}")


if __name__ == "__main__":
    main()
