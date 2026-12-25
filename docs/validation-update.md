# Validation update

## Passed locally

- 53 backend tests, including a separate HTTP worker process.
- 3 frontend component tests and 9 Chrome browser tests.
- TypeScript, ESLint and the Vite production build.
- Compiled dashboard, assets and API smoke test.

The backend test client emitted one Starlette deprecation warning.

## Independent research results

MASSIVE 1.1 was evaluated on 500 test utterances each in English, Tamil, Hindi, Spanish and French. The corpus uses different intent labels. The experiment measured confidence and language identification. See `reports/massive-ood.json`.

The exploratory lexical novelty study used MASSIVE development data to select a threshold. On its held-out sample it flagged 494 of 500 out-of-domain utterances and 2 of 18 bundled in-domain examples. The policy now requests review for low similarity. This small synthetic in-domain sample limits generalization. See `reports/ood-study.json`.

The LaLonde analysis processed 614 real observations. Its limited adjustment set provides an illustrative estimate with a conditional interval. It does not establish the treatment effect. See `reports/lalonde-study.json`.

## Remaining work

- Independent, annotated in-domain multilingual examples and broader causal study designs.
- Cross-host deployment validation. The remote worker was tested across processes on one host.
- Docker execution. Docker was unavailable in the local environment.
- Verified reviewer identity integration and production operational validation.
- Manual screen-reader and broader accessibility review.
