# Scheduler falsifier hardening

The simulator must distinguish inexpensive incomplete work from genuine savings on the same completed workload. A successful local audit check is required before a GO verdict. This patch builds on the unequal-power capacity fix in `scheduler-capacity-audit`, without changing the exchange, execution, wallet, or anchoring paths.

## Changes

- Choose the best completion rate before minimising energy cost, with a deterministic tie-break.
- Compare greedy and orchestrator savings only when both completed every job. Incomplete cost totals remain diagnostics, and the CLI suppresses unsupported savings claims.
- Require literal successful local audit verification and the expected number of newly appended records.
- Reject invalid numeric inputs, duplicate or empty job IDs, noninteger job windows, nonpositive capacity, and nonfinite calculated metrics. A negative, infinite, NaN, or Boolean coordination cost cannot generate a GO verdict.

## Reproduce

```sh
python -m unittest discover -s tests -p 'test_scheduler*.py' -v
python -m pytest -q tests/test_orchestrator.py
```

Exact synthetic test inputs are in the tests. On Python 3.13.14, the six new test methods (including subcases) pass, the three existing capacity tests pass (including 200 deterministic schedules), and the 22 existing orchestrator tests pass, including actual local HCS-log writes and verification. The prior capacity-audit baseline fails 17 new assertions and raises two errors in the new regression suite, while the existing 25 tests pass. The new positive-control fixture still returns GO when the same complete-work comparison and verified audit meet the thresholds. An independent source reviewer checked the exact candidate and final regression.

Source commit 73b76ef49ef5d2c7d7637c2fbda2afbb1a63408c; candidate SHA-256 `5ba008122a321e7120a454cdf66c52ef9ee70ab861422ed1ec5189f1e2436974`; test SHA-256 `5d4ac0d1661c3a32b87895c2489f66266ae9cf209eaf8e7fbe3f8288a0e8560e`.

## Scope

Local simulation and trusted LocalHCS only. Message counts are not independent proof of semantic event identity or external effect; the other audit and anchor-queue issues are separate. The fixed-at-arrival baseline deliberately ignores the facility cap. The existing absolute capacity tolerance is inherited, not a proof for arbitrarily tiny physical capacities. Full repository tests and CI have not been verified. No production operation, real HCS anchoring, measured electricity savings, or actual trading.
