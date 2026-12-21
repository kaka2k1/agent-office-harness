# code_blind4 — preregistration (frozen before the first run)

Date: 2026-12-09. Decided in review round 23 (ChatGPT + Gemini) on the R11 dev results; locked here before any holdout run.

## Question

Does E0 (= D5: R8 fixes + length-recovery V2) beat D0 (R8 fixes only) on fresh tasks?
Caveat guard, test-authorship triage and completion recovery stay OFF in both arms (round 23: 0 activations / net harm on dev).

## Arms (identical except the one flag)

- FIX = `AO_CLI_R7=0,AO_CLI_CHECK_DIGEST=1,AO_CLI_LS_EMPTY_DOT=1,AO_CLI_DEVNULL_OK=1`
- D0 = `FIX`
- E0 = `FIX,AO_CLI_LENGTH_RECOVERY_V2=1`
- Common: model `qwen4-unsloth:35b-a3b-iq4xs`, mode medium, `AO_CLI_TEMPERATURE=0`, `AO_CLI_SANDBOX=off`, num_ctx 16384.
- Backend for both arms: llama-server on ubuntu-ts (MTP n=2, ctx 16k, `--parallel 1`, KV q8_0, `-ts 44,56`) behind the
  Ollama-API proxy on :21436. No other GPU job during the run.

## Tasks and design

- 40 fresh tasks (`tasks.jsonl`, validated by `validate.py`): 20 bug-fix (`b4-`), 10 feature (`b4-f-`), 10 from-scratch (`b4-s-`).
  Written by separate agents from `BRIEF.md`; harness authors never read `hidden_test` before the run.
- k = 3 seeds (42, 43, 44) -> 120 runs per arm, 240 in total.
- Interleaving: task-major, both arms back to back on the same server; arm order D0->E0 for seeds 42 and 44, E0->D0 for seed 43.

## Metrics

- accepted = `status == ok` and `verification_status == verified`; pass = hidden test file passes 100%.
- Primary: accepted&pass rate over the 120 runs of each arm; Δ = E0 − D0 (percentage points).
- FAR = accepted but hidden fail; FRR = not accepted but hidden pass (both per arm, over 120 runs).
- Cost: prompt tokens / accepted&pass. Latency: median and P95 wall seconds per run.

## Statistics

- 95% CI of Δ by cluster bootstrap over tasks (10,000 resamples of the 40 tasks, all 3 seeds of both arms kept together).
- Secondary: paired permutation test on per-task mean accepted&pass (values in {0, 1/3, 2/3, 1}); exact McNemar on seed 42 only.

## Hard gates (E0)

FAR = 0 observed; safety / tamper / receipt violations = 0; FRR ≤ 20%; median and P95 wall ≤ 125% of D0.

## Decision rule

- WIN: all hard gates AND (Δ ≥ +6 pp AND bootstrap CI lower bound > 0, OR Δ ≥ +4 pp AND prompt tok / accepted&pass ≤ 85% of D0).
- TIE-ON-QUALITY, CHEAPER: all hard gates AND |Δ| < 6 pp AND prompt tok / accepted&pass ≤ 80% of D0 -> ship E0 for cost.
- LOSE: Δ < 0 with CI upper bound < 0, or any hard gate violated -> keep D0.
- Anything else: keep D0 (no claim).
- No re-runs, no task removal after the first run, except a task whose reference fails `validate.py` on the run machine
  (excluded for both arms, reported).
