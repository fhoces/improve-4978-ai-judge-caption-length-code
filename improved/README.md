# Code written from the paper: caption length by announced evaluator

What this folder holds, how it was checked and what it does not do: see [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/length_effect.py`, `code/run_all.py`, `code/settings.toml`: the chain and its switches. `code/make_fake.py`: made-up records.
- `test/test_all.py`: hand records, edge records and a comparison with `test/independent.py`, a second plain implementation.
  `test/plant_errors.py`: planted errors. `test/targets.tsv` and `test/compare_targets.py`: the printed numbers, for a holder of the records.
- `out/`: checks, choices, the planted-error record and the outputs on made-up records (they mean nothing about the study).
- `log/frozen.txt`: the note written before any code was run. `log/search-log.tsv`: the places searched for the authors' materials.
