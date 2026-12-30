# Improvement of "When an AI Judges Your Work: The Hidden Costs of Algorithmic Assessment" (Almog, Lippman and Martin)

arXiv 2603.02076, version 1 (January 2026); a newer version (December 2026) with an online appendix is on an author's site.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from the experiment records as the paper describes them to its main number, the mean caption length when
participants expect ChatGPT rather than a human to judge their work, with the test and the regressions of the newer version. It was tested on
made-up records only and was never run on the authors' data. Everything is in `improved/`. It holds none of the authors' materials and no
input data.

## Where to get the original materials

- **The paper**: arXiv version 1, https://arxiv.org/abs/2603.02076. Newer version: https://martinonline.org/daniel/files/AI_Judges_Work_20261206/main.pdf
  and its appendix, https://martinonline.org/daniel/files/AI_Judges_Work_20261206/appendix.pdf. The authors published no code and no data that
  could be reached. The newer version names a supplement of result files without an address. Section 2 of the report lists the places searched.
- **Experiment records** (one record per caption: participant, round, image, caption text; one record per participant: announced evaluator and
  four background answers): not published, held by the authors. The paper does not say how they can be obtained.

## Running

Python 3.11 or later with numpy 1.26, pandas 2.2, scipy 1.13 and statsmodels 0.14. From `improved/`:

    python3 code/make_fake.py inputs/made-up                                    # made-up records, seed 20241108
    python3 code/run_all.py inputs/made-up                                      # writes out/results.tsv, out/sample.tsv, out/checks.txt
    python3 test/test_all.py --code code --made-up inputs/made-up               # hand records, edge records, second implementation
    python3 test/plant_errors.py --code code --made-up inputs/made-up           # 19 planted errors, each must fail the tests

With the real records, the inputs folder holds `captions.csv` and `participants.csv` (columns as in the made-up files), and
`python3 test/compare_targets.py out/results.tsv` compares the results with the printed numbers. Every choice the paper leaves open is a named
switch in `code/settings.toml`, listed with its place in the paper in `out/choices.tsv`.
