# Independent validation and remote workers

## Multilingual stress test

The MASSIVE 1.1 corpus is by FitzGerald et al., distributed by Amazon under CC BY 4.0. See the [official repository](https://github.com/alexa/massive) and [paper](https://aclanthology.org/2023.acl-long.235/). The archive is downloaded only when requested and cached locally. Reports contain aggregate results and the archive hash.

~~~powershell
.\.venv\Scripts\python.exe scripts/massive_benchmark.py --download --limit 500
.\.venv\Scripts\python.exe scripts/ood_study.py --limit 100
~~~

MASSIVE labels do not match the three project actions. The benchmark measures confidence and language identification on out-of-domain utterances. The novelty study selects a lexical similarity threshold using bundled validation examples and the MASSIVE development split. Its held-out in-domain sample is small and synthetic. The policy uses the threshold to request review. Lexical similarity can miss unfamiliar inputs and flag valid paraphrases. Further independent in-domain annotation is needed.

## Observational study

~~~powershell
.\.venv\Scripts\python.exe scripts/lalonde_study.py --download
~~~

The script uses the MatchIt LaLonde sample from [Rdatasets](https://github.com/vincentarelbundock/Rdatasets). See the [MatchIt documentation](https://rdrr.io/cran/MatchIt/man/lalonde.html). It compares positive 1978 earnings by treatment, standardized over marital and degree status. The output is exploratory. The limited adjustment set cannot establish a causal effect. The report includes the input hash and overlap diagnostics.

## Remote research workers

The coordinator can dispatch intent and causal stages to another process through the optional remote worker protocol. Governance and audit remain on the coordinator. Remote evidence can never produce an automatic allow. The protocol is disabled by default and intended only for controlled research environments. It has no verified reviewer identity integration.

On the coordinator set `SYNAPTIC_REMOTE_WORKERS=1` before starting the API. Submit jobs through `POST /api/jobs`. From the backend directory run:

~~~powershell
..\.venv\Scripts\python.exe -m synaptic.remote_worker --coordinator http://127.0.0.1:8000
~~~

Use the coordinator address for a separate research host. The worker needs the same project version. The automated integration check uses separate processes on one host. Cross-host deployment has not been validated.

## Built application

~~~powershell
npm.cmd run build --prefix frontend
.\.venv\Scripts\python.exe scripts/production_smoke.py
~~~

This checks the compiled dashboard, static assets and API on a local server. Docker execution requires an available Docker installation. Browser keyboard checks cover skip navigation and focus. Manual assistive-technology testing remains necessary.
