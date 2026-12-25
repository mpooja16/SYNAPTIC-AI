# Advanced validation record

The local development run passed 49 backend tests, 3 frontend component tests and 8 Chrome browser tests. TypeScript, ESLint and the Vite production build passed. The browser suite used a separate worker process and checked persisted job completion. The Python test run reported one Starlette test-client deprecation warning.

The causal study used 30 trials of 500 synthetic observations with seed 42. The true risk difference was 0.10. The unadjusted estimator had RMSE 0.373 and the adjusted estimator had RMSE 0.061. Conditional interval coverage was 26 of 30 trials. This small simulation is illustrative.

## Remaining validation

- Evaluate the frozen intent model on independently collected, appropriately licensed multilingual data.
- Design and validate causal studies using real observations and defensible assumptions.
- Build and run the container configuration in an environment with Docker.
- Validate cross-host orchestration, deployment operations and reviewer identity before production use.
- Expand browser and accessibility coverage.
