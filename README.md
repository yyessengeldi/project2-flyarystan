# FlyArystan: aircraft rotation and delay chains (Project 2, Task 2)

Bottleneck: aircraft turnaround. One late departure pushes the next flights of the same plane late.
Data: SIMULATED flight log (seed 42) built around three real public anchors (see `data_note.pdf`).

| File | What it is |
|---|---|
| `data_raw.csv` | simulated log as generated, deliberately dirty (5,525 rows) |
| `data_clean.csv` | cleaned file (5,436 rows) |
| `data_dictionary.csv` | every column: meaning, type, unit, range, missing code |
| `analysis.ipynb` | cleaning steps + 3 hypothesis tests (H0/H1 pairs) |
| `data_note.pdf` | sources, how data was built, bias check, limits |
| `memo.pdf` | 1-page memo: problem, bottleneck, H1, H0, result, advice |
| `generate_raw.py`, `build_notebook.py`, `build_docs.py` | scripts that rebuild everything |

Reproduce: `python generate_raw.py && jupyter nbconvert --to notebook --execute --inplace analysis.ipynb`
(needs pandas, numpy, scipy, matplotlib). Results: `results.json`, `chart.png`.
