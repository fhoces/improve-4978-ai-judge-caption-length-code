# Improvement report: When an AI Judges Your Work

| | |
|---|---|
| Study | When an AI Judges Your Work: The Hidden Costs of Algorithmic Assessment |
| Authors | David Almog, Lucas Lippman and Daniel Martin, 2026 |
| Version used | arXiv version 1 (January 2026), https://arxiv.org/abs/2603.02076; also the newer version of December 2026 on an author's site, "When an AI Judges Your Work: Behavioral Responses to Algorithmic Assessment", https://martinonline.org/daniel/files/AI_Judges_Work_20261206/main.pdf, with its online appendix |
| Census score before | 2 of 6: method described in detail; no code or data published that can be reached |
| Census score after | 3 of 6: code of ours, written from the paper, from the experiment records to the main number; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus (build, and a second check by a separate agent that did not build it), under the census project's improvement protocol |
| Cost | 5.79 dollars at API list prices: 2.77 for the searches, the code and its checks and 3.02 for the second check and this repository |

## 1. Summary
The authors published no code or data, and the newer version names a supplement of result files without giving its address. This repository adds code, written from the paper, that goes from the experiment records the paper describes to its main number: the mean caption length under each announced evaluator, the difference, its test, and the regression of the newer version. The code was tested on made-up records only, so it shows how the number is computed but does not reproduce it.

## 2. What the authors published
The paper in two versions and an online appendix. No data, no code. The newer version refers to a supplement (result files and a folder of model protocols) with no address. Places searched on 29 December 2026 (ten requests): GitHub repositories and code (nothing of the study); DataCite (no candidate); Zenodo, by title words and by both exact titles (nothing); the papers page of an author's site (the paper and the online appendix only); another author's research page (a link to the newer paper only); Crossref (no record); a guessed supplement folder beside the newer paper (refused, as is the folder of the paper itself). OSF refuses the network used and was not searched. Harvard Dataverse was out of service and was not searched. The preregistration (AsPredicted) was not opened. An earlier search on 24 December 2026, when the study was scored, found nothing either.

## 3. What was improved
Code in `code/`. It keeps the 20 paid rounds, keeps the participants who completed them, drops repeated records of the same image whose text starts the same way, counts characters including spaces and punctuation, and computes the mean length under each evaluator over captions, the difference (ChatGPT minus human), a two-sided test of means, and the regression of length on the ChatGPT assignment with standard errors clustered by participant, without and with image fixed effects and the four background controls of the newer version. It also gives the difference in standard deviations of caption length. Every choice the paper leaves open is a named switch in `code/settings.toml`.

A generator of made-up records (`code/make_fake.py`) writes files with the layout the code expects and with the sizes the paper describes (103 and 105 participants, a practice round and 20 paid rounds, four repeated records in the ChatGPT arm, a few blank times, a few captions outside the instructed range). The gap between arms and the spreads in the generator are arbitrary and are not the paper's results.

## 4. How it was checked
- Hand-made records with answers worked out by hand (means, difference, counts, the dropped repeat): passed.
- A second, plain implementation written apart from the main code (`test/independent.py`), run on the made-up records: means, difference, test statistic, standard deviation, both regression coefficients and their clustered standard errors agree to six decimals.
- Seven planted errors, each placed in a copy of the code: arms swapped, a participant who did not finish kept, a repeated record kept, length counted in words, means over participants instead of over captions, the practice round kept, standard errors clustered by caption. Each makes the tests fail on wrong numbers (`out/planted-errors.txt`).
- Second check. A separate agent wrote its own short program for the main comparison from the paper and the note written before the build, without reading this code, and ran it on the same made-up records: every number agreed to six decimals (arm means, difference, both tests, standard deviation, both regressions and their clustered standard errors, 4,156 captions, 208 participants).
- Second check, twelve more planted errors in places the first tests did not reach: the repeat rule keeping the later record, captions outside 150 to 400 characters dropped, "experienced" coded as more than 452, "older" coded as 35 or more, "female" coded as not male, the standard deviation over all captions, image fixed effects replaced by round fixed effects, background answers attached to the wrong participant, a repeat key without the participant, a repeat key without the image, Student's test in place of Welch's, and completion counted as 20 records rather than all 20 rounds. Five of them first passed the tests. Edge records with hand answers were added (repeat key, completion, the four controls at their cut-offs), and now all nineteen planted errors fail the tests. The main code was not changed by the check, apart from one new reading of the repeat rule (section 6); the outputs did not move.
- Internal checks of each run (`out/checks.txt`), for example that the unadjusted regression coefficient equals the difference of caption means.
- A run from a clean copy gives the same made-up files and the same outputs, byte for byte.
- No comparison with the printed numbers was possible: there are no data of the authors to run on.

## 5. What it does not do
It does not reproduce the paper's numbers (229 and 251 characters; 21.89 and 21.76 in the newer version). Every number in `out/` comes from made-up records and means nothing about the study. It does not cover the grades, the pasting measures or any other result. It does not rebuild the experiment software or the grading by ChatGPT or by human raters.

## 6. Choices the paper does not state
- Length of the text prefix that marks a repeated record: 30 characters. Which record of a pair is kept: the earlier. The newer version says only that four repeated image/text-prefix records were excluded, and its Table A.2 shows four empty ChatGPT slots; this fits four later records, or two pairs with both records dropped. The second reading is the switch value "none". These readings touch at most 4 of 4,160 captions, but that can move the difference by up to a few tenths of a character, enough to matter for the two-decimal figure 21.89.
- Counting unit: code points (the alternative counts as a JavaScript character counter does; they differ only for characters such as emoji). Spaces at the ends are kept.
- Test of means: Welch (the alternative is Student's). With two arms of nearly equal size the two tests give almost the same statistic. The arXiv version does not say whether its test treats each caption as independent. For the same contrast the newer version reports p = 0.014 with standard errors clustered by participant; the code gives both the caption-level test and the clustered regression.
- Standard deviation for the effect in standard deviations: the spread of caption length under human assignment (the newer version scales other effects this way); the alternative is the spread over all captions. The arXiv version does not say which. With a gap of about 22 characters and 27.8 percent of a standard deviation, a spread over all captions would be about 1 percent larger than a spread within one arm, enough to change the third digit of 0.278.
- Whether the raw records hold participants who stopped early is not stated; the code keeps only those who completed the 20 paid rounds, as the newer version describes the sample.
- Which version each step follows. Both versions: paid rounds 1 to 20 after a practice round, the arm sizes, length in characters, means over captions. The newer version only: the completion rule (208 participants completing 20 paid rounds), the exclusion of repeated records (4,156 captions), counting spaces and punctuation, the four background controls with image fixed effects, and clustering by participant (Table A.4). The arXiv version only: the arm means of 229 and 251, the test with p < 0.0001, and 27.8 percent of a standard deviation. The code applies the newer version's sample rules to every output, including the arXiv numbers; the arXiv version does not say whether it excluded the four repeated records.
Details with the place in the paper for each: `out/choices.tsv`.

## 7. How to get the data
The experiment records (captions with their round, image and announced evaluator, and the participants' background answers) are held by the authors and are not public. The repository holds no data. The layout the code expects is described at the top of `code/length_effect.py` and in the made-up files.

## 8. How to run it
Python 3.11 or later with numpy 1.26, pandas 2.2, scipy 1.13 and statsmodels 0.14. From the folder `improved/`:
- `python3 code/make_fake.py inputs/made-up` writes made-up records.
- `python3 code/run_all.py <inputs folder>` runs every step and writes `out/results.tsv`, `out/sample.tsv` and `out/checks.txt`.
- `python3 test/test_all.py --code code --made-up inputs/made-up` runs the tests; `python3 test/plant_errors.py --code code --made-up inputs/made-up` shows that each planted error fails them.
- With the real records: `python3 test/compare_targets.py out/results.tsv` compares the results with the printed numbers in `test/targets.tsv`.

## 9. Files
- `code/`: the analysis, the settings file and the generator of made-up records.
- `test/`: the tests, the second implementation, the planted errors and the printed numbers.
- `out/`: results from made-up records, the choices table, the planted-error record.
- `log/`: the note written before any result, and the search record.
- `inputs/SOURCES.tsv`: the made-up files (made again by the generator, not kept here) and the paper's addresses.
- `IMPROVEMENT-REPORT.md` (this file) and `README.md` at the top; everything else is in `improved/`.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 3 of 6, does not change.
