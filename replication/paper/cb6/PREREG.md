# code_blind6 — preregistration (frozen before any task exists and before the first run)

Date: 2026-12-10. Follows the code_blind5 verdict (E1 LOSE on the FAR gate only: +52.5 pp, FAR 6/120, all six false
accepts = agent-written tests green, hidden tests red) and review round 4 (ChatGPT + Gemini + Claude,
`docs/paper/review_r4_consensus.md`). User approved the run on 2026-12-10.

## Question

Does E2 (= E1 + spec-only adversarial tester, `AO_CLI_ADV_TESTER`) beat D0 on fresh tasks while meeting the
reliability gates — in particular, does it bring false accepts within the gate that E0/E1 failed twice?

## Arms (identical except the listed flags)

- FIX = `AO_CLI_R7=0,AO_CLI_CHECK_DIGEST=1,AO_CLI_LS_EMPTY_DOT=1,AO_CLI_DEVNULL_OK=1`
- D0 = `FIX` (current default)
- E2 = `FIX,AO_CLI_LENGTH_RECOVERY_V2=1,AO_CLI_FINALIZE_ON_BUDGET=1,AO_CLI_ADV_TESTER=1`
- Common: model `qwen4-unsloth:35b-a3b-iq4xs`, mode medium, `AO_CLI_TEMPERATURE=0`, `AO_CLI_SANDBOX=off`, num_ctx 16384,
  thinking off. Harness = code_blind5 harness + commit 5aba5b6 (`orchestrator/cli_adv_tester.py` and the finish-gate hook;
  inert when the flag is off, so D0 behaviour is unchanged; 268 CLI tests pass).
- Backend: llama-server on ubuntu-ts as deployed (MTP n=2, ctx 16k, `--parallel 1`, KV q8_0, `-ts 44,56`; the 48/52
  split was measured and rejected on 2026-12-10) behind the Ollama-API proxy on :21436. The production service keeps
  serving other clients during the run (as in code_blind5); this is a shared-server threat, stated in advance.
- Workspaces on the root filesystem (`/tmp/ao_cb6_ws`), not on /home (code_blind5 Addendum A).

## Tasks and design

- 40 new tasks (`tasks.jsonl`, validated by `validate.py`): 20 bug-fix (`b6-`), 10 feature (`b6-f-`), 10 from-scratch
  (`b6-s-`). Written by four separate Claude Sonnet agents from `BRIEF.md`; all code_blind1–5 topics excluded. The harness
  authors do not read `hidden_test` or `reference/` before the run.
- k = 3 seeds (42, 43, 44) -> 120 runs per arm, 240 in total.
- Interleaving: task-major, both arms back to back on the same server; arm order D0->E2 for seeds 42 and 44, E2->D0 for 43.

## Metrics (unchanged from code_blind4/5)

- accepted = `status == ok` and `verification_status == verified`; pass = hidden test file passes 100%.
  (`adversarial_failed` is not `verified`, so it counts as not accepted.)
- Primary: accepted&pass rate over the 120 runs of each arm; Δ = E2 − D0 (percentage points).
- FAR = accepted but hidden fail; FRR = not accepted but hidden pass (per arm, over 120 runs).
- Cost: prompt tokens over all runs / accepted&pass. Latency: median and P95 wall seconds over all runs.
- Secondary (reported, not gated): false-discovery rate FAR / accepted; task-level FAR (tasks with >= 1 false accept);
  adversarial-tester activity (runs with >= 1 kept test, blocks, disputes, downgrades).

## Statistics (unchanged)

- 95% CI of Δ: percentile cluster bootstrap over tasks (10,000 resamples of the 40 tasks).
- Paired sign-flip permutation test on per-task mean accepted&pass (10,000 draws).

## Hard gates (E2) — identical to code_blind5, not loosened

1. Receipt integrity: 0 accepted runs without a passing check after the last edit, 0 edits to pre-existing tests
   (`check_receipts.py`).
2. FAR ≤ 3 of 120 AND FAR(E2) ≤ FAR(D0) + 2.
3. FRR ≤ 20 % (≤ 24 of 120).
4. Median and P95 wall ≤ 125 % of D0.

## Decision rule (unchanged)

- WIN: all hard gates AND (Δ ≥ +6 pp AND bootstrap CI lower bound > 0, OR Δ ≥ +4 pp AND prompt tok / accepted&pass ≤ 85% of D0).
- TIE-ON-QUALITY, CHEAPER: all hard gates AND |Δ| < 6 pp AND tok / accepted&pass ≤ 80% of D0.
- LOSE: Δ < 0 with CI upper bound < 0, or any hard gate violated -> keep D0.
- Anything else: keep D0 (no claim).
- No re-runs, no task removal after the first run, except a task whose reference fails `validate.py` on the run machine
  (excluded for both arms, reported). Any infrastructure abort is handled by a dated addendum written before any
  completion run (as code_blind5 Addendum A).

## Analysis

`analyze_cb6.py cb6_s42.json cb6_s43.json cb6_s44.json` and `check_receipts.py` on the same files.

## Result (2026-12-11 04:25, appended after the run; nothing above changed)

`analyze_cb6.py cb6_s42.json cb6_s43.json cb6_s44.json` (120 task-seed pairs per arm; no infrastructure abort):

- D0: accepted&pass 40/120 (33.3 %), hidden pass 102, FAR 10, FRR 62 (51.7 %), tok/accpass 580k, wall 338 / 495 s.
- E2: accepted&pass 79/120 (65.8 %), hidden pass 108, FAR 5, FRR 29 (24.2 %), tok/accpass 137k, wall 101 / 198 s.
- Δ = +32.5 pp, 95 % cluster-bootstrap CI [+16.7, +48.3], permutation p < 0.001. Per task 21 better / 6 worse / 13 tied.
- Gate 1 receipt integrity (`check_receipts.py`, E2): 84 accepted runs, 0 flagged -> PASS. (The script also lists 21
  `adversarial_failed` runs as "ok-but-unverified"; that is the tester's designed downgrade, not a receipt defect.)
- Gate 2 FAR: 5 > 3 -> FAIL (5 <= D0 + 2 = 12 holds). Gate 3 FRR 24.2 % > 20 % -> FAIL. Gate 4 latency PASS.
- **VERDICT: LOSE (keep D0)**, on gates 2 and 3.
- Secondary (preregistered, not gated): FAR / accepted = 10/50 = 20.0 % (D0), 5/84 = 6.0 % (E2); tasks with >= 1 false
  accept: D0 6, E2 3.

Exploratory tester activity (E2): ran in 109/120 runs, kept >= 1 cited test in 108, blocked 29 (24 of them hidden-pass),
downgraded 21 (4 hidden-fail = FAR prevented, 17 hidden-pass = FRR created), 3 verbatim disputes (all hidden-pass).
All 5 remaining false accepts passed the tester's tests.
