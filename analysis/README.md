# analysis

| file | what it does | needs |
|---|---|---|
| `temperature_interval.py` | Principal replay rate and the bootstrap interval for the matched temperature difference | this release |
| `table14_from_digests.py` | Table S7, Table 14 and the upper part of Table S8, apart from the November HIBP and top-score values | this release |
| `revision_analysis.ipynb` | Full analysis: corpus rebuilt from the call logs, all measures, tables and figures, the November collection and its analysis | the private plaintext logs; Google Colab |
| `build_november_digest.py`, `maxsim.c` | How `november_sha1_metadata.csv` and `november_calls_accounting.csv` were built from the raw logs | the private plaintext logs; gcc |

From the release folder: `python analysis/temperature_interval.py` and `python analysis/table14_from_digests.py` (Python 3, numpy, pandas).
