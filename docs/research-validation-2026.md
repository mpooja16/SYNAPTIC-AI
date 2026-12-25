# Language and causal validation

## Language identification

Latin-script identification uses character trigram and four-gram cosine profiles for English, Spanish and French. The profiles were built from 1,500 training utterances per locale from Amazon MASSIVE 1.1. A fixed margin of 0.025 and a minimum of four letters allow abstention. Tamil and Devanagari use script rules. Tamil-English detection recognizes mixed Tamil and ASCII letters.

The dataset is by FitzGerald et al. and distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [MASSIVE paper](https://aclanthology.org/2023.acl-long.235/) and [dataset repository](https://github.com/alexa/massive). The derived profile counts include source attribution and archive hash.

~~~powershell
.\.venv\Scripts\python.exe scripts/train_language_profiles.py
.\.venv\Scripts\python.exe scripts/evaluate_language_profiles.py
~~~

For a fresh installation, install the Python dependencies using the [README](../README.md). Download the official MASSIVE archive to `.cache/massive-1.1.tar.gz` with the following command from the project root. The download is optional when the archive already exists.

~~~powershell
.\.venv\Scripts\python.exe scripts/massive_benchmark.py --download --limit 500
~~~

Then run the profile training and evaluation commands above. Training writes `backend/synaptic/data/language_profiles.json` and evaluation writes `reports/language-profile-evaluation.json`. Training replaces the bundled profiles. Use a working copy if you need to preserve them.

| Locale | Previous accuracy | Profile accuracy | Profile coverage |
| --- | --- | --- | --- |
| English | 92.2% | 92.2% | 92.4% |
| Spanish | 81.2% | 94.6% | 95.8% |
| French | 80.4% | 94.2% | 94.6% |

Each row uses 500 official test utterances. Training and testing use separate official splits, but parallel translations can share templates. Accuracy counts abstentions as errors. These results cover language identification, and project intent labels still need independent in-domain annotation.

## Experimental comparison

The experimental study also requires the MatchIt LaLonde observational CSV at `.cache/lalonde.csv`. Download it first, then download the NSW experimental CSV to `.cache/nsw_mixtape.csv` and run the comparison.

~~~powershell
.\.venv\Scripts\python.exe scripts/lalonde_study.py --download
.\.venv\Scripts\python.exe scripts/experimental_study.py --download
~~~

The scripts write `reports/lalonde-study.json` and `reports/experimental-study.json`. Existing cached CSV files are reused. The `--csv`, `--experimental` and `--observational` options can point to local copies. On macOS or Linux, replace the PowerShell interpreter path with `.venv/bin/python`.

The study uses the [NSW experimental sample](https://cran.r-project.org/package=causaldata) and the MatchIt LaLonde sample. It compares the probability of positive 1978 earnings. The NSW sample has 445 records and the unadjusted difference is 0.1106. Standardization over marriage and degree status gives 0.1029. The observational sample has 614 records and the standardized difference is 0.0087.

The experimental estimate is uncertain, and the samples may share treated participants. The permutation test assumes complete random assignment under a sharp null. The observational adjustment may omit confounders. This comparison does not validate causal claims for the application’s simulated scenarios. Input hashes, intervals and assumptions appear in `reports/experimental-study.json`.
