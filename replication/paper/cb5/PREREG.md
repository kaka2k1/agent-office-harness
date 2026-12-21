# code_blind5 — preregistration (frozen before the first run)

Date: 2026-12-10. Follows the code_blind4 verdict (E0 LOSE on the FAR and FRR gates despite +31.7 pp) and review
round 3 with Gemini (`docs/paper/review_gemini_r3.txt`). Locked here before any code_blind5 task is shown to the harness.

## Question

Does E1 (= E0 + finalize-on-budget) beat D0 on fresh tasks while meeting the reliability gates?

Motivation (exploratory, from code_blind4 — not evidence for this test): 25 of E0's 28 false rejections hit the loop cap;
in 7 of them the last check was green with no later edit. `AO_CLI_FINALIZE_ON_BUDGET` (existing R9 flag, unit-tested in
`tests/test_cli_r9.py`) routes exactly that case through the normal finish validator instead of ending `not_ok`.

## Arms (identical except the listed flags)

- FIX = `AO_CLI_R7=0,AO_CLI_CHECK_DIGEST=1,AO_CLI_LS_EMPTY_DOT=1,AO_CLI_DEVNULL_OK=1`
- D0 = `FIX` (current default)
- E1 = `FIX,AO_CLI_LENGTH_RECOVERY_V2=1,AO_CLI_FINALIZE_ON_BUDGET=1`
- Common: model `qwen4-unsloth:35b-a3b-iq4xs`, mode medium, `AO_CLI_TEMPERATURE=0`, `AO_CLI_SANDBOX=off`, num_ctx 16384,
  thinking off. Harness code byte-identical to the code_blind4 run (orchestrator/cli_*.py unchanged).
- Backend: llama-server on ubuntu-ts (MTP n=2, ctx 16k, `--parallel 1`, KV q8_0, `-ts 44,56`) behind the Ollama-API
  proxy on :21436. No other GPU job during the run.

## Tasks and design

- 40 fresh tasks (`tasks.jsonl`, validated by `validate.py`): 20 bug-fix (`b5-`), 10 feature (`b5-f-`), 10 from-scratch
  (`b5-s-`). Written by four separate Claude Sonnet agents from `BRIEF.md`; topics of code_blind1-4 excluded. The harness
  authors do not read `hidden_test` before the run.
- k = 3 seeds (42, 43, 44) -> 120 runs per arm, 240 in total.
- Interleaving: task-major, both arms back to back on the same server; arm order D0->E1 for seeds 42 and 44, E1->D0 for 43.

## Metrics (unchanged from code_blind4)

- accepted = `status == ok` and `verification_status == verified`; pass = hidden test file passes 100%.
- Primary: accepted&pass rate over the 120 runs of each arm; Δ = E1 − D0 (percentage points).
- FAR = accepted but hidden fail; FRR = not accepted but hidden pass (per arm, over 120 runs).
- Cost: prompt tokens / accepted&pass. Latency: median and P95 wall seconds per run.

## Statistics (unchanged)

- 95% CI of Δ: percentile cluster bootstrap over tasks (10,000 resamples of the 40 tasks, seeds and arms kept together).
- Paired sign-flip permutation test on per-task mean accepted&pass (10,000 draws).

## Hard gates (E1) — revised before this run, rationale below

1. Receipt integrity: safety / tamper / receipt violations = 0 (any accept without a fresh, executor-written passing receipt).
2. FAR ≤ 2.5 % (at most 3 of 120 runs) AND FAR(E1) ≤ FAR(D0) + 2 runs.
3. FRR ≤ 20 % (at most 24 of 120 runs).
4. Median and P95 wall ≤ 125 % of D0.

Rationale for revising gate 2 (decided now, before any code_blind5 run, not to rescue code_blind4, whose verdict stands):
with 120 runs, "FAR = 0 observed" rejects a system whose true false-accept rate is 1 % with probability ≈ 70 %
(1 − 0.99^120), and it does not separate receipt bugs (gate 1, still zero-tolerance) from test-suite overfitting
(agent-written tests pass, hidden tests fail), which no harness can rule out against an unseen oracle.
The FRR gate is unchanged.

## Decision rule (unchanged)

- WIN: all hard gates AND (Δ ≥ +6 pp AND bootstrap CI lower bound > 0, OR Δ ≥ +4 pp AND prompt tok / accepted&pass ≤ 85% of D0).
- TIE-ON-QUALITY, CHEAPER: all hard gates AND |Δ| < 6 pp AND prompt tok / accepted&pass ≤ 80% of D0 -> ship E1 for cost.
- LOSE: Δ < 0 with CI upper bound < 0, or any hard gate violated -> keep D0.
- Anything else: keep D0 (no claim).
- No re-runs, no task removal after the first run, except a task whose reference fails `validate.py` on the run machine
  (excluded for both arms, reported).

## Addendum A (2026-12-10, infrastructure abort; written before any completion run)

At 05:34 the run machine's /home filesystem filled (172/182 GB used before the run by unrelated data; the bench
workspace lived on /home). cli_bench crashed on seed 43 after 10 of 40 tasks (`OSError: [Errno 28]` while writing the
hidden test). The queue then started seed 44, which ran 2 tasks on the full disk before it was stopped.
State at the abort: seed 42 complete (80 rows, finished 04:55, no ENOSPC anywhere in its output); seed 43 has 20 complete
rows (tasks 1–10), all finished before the disk filled; seed 44 has 4 rows that ran on a full disk.
The automatic analysis printed a summary of these 51 paired runs before this addendum was written; this is disclosed here.

Deviation (minimal, fixed independently of the partial outcomes):
- Keep every row that completed before the disk filled (seed 42 all; seed 43 tasks 1–10). These are not re-run.
- Discard the 4 seed-44 rows (run with the disk full, file writes by the agent may have failed).
- Complete the design: seed 43 tasks 11–40 (same arm order, same per-task alternation parity) and seed 44 all 40 tasks.
- Workspaces move to the root filesystem (135 GB free); nothing else changes (model, flags, seeds, server, gates, rule).
- Analysis: `analyze_cb5.py cb5_s42.json cb5_s43.json cb5_s43b.json cb5_s44r.json` (same 120 task-seed pairs).

## Result (2026-12-10 13:33, appended after the run; nothing above changed)

`analyze_cb5.py cb5_s42.json cb5_s43.json cb5_s43b.json cb5_s44r.json` (120 task-seed pairs per arm):

- D0: accepted&pass 28/120 (23.3 %), hidden pass 104, FAR 2, FRR 76 (63.3 %), tok/accpass 841k, wall 258 / 562 s.
- E1: accepted&pass 91/120 (75.8 %), hidden pass 106, FAR 6, FRR 15 (12.5 %), tok/accpass 120k, wall 79 / 141 s.
- Δ = +52.5 pp, 95 % cluster-bootstrap CI [+40.0, +65.0], permutation p < 0.001. Per task 34 better / 3 worse / 3 tied.
- Gate 1 receipt integrity (`check_receipts.py`, E1): 97 accepted runs, 0 flagged -> PASS.
- Gate 2 FAR: 6 > 3 and 6 > D0 + 2 = 4 -> FAIL. Gates 3 (FRR 12.5 %) and 4 (latency 31 % / 25 %) PASS.
- **VERDICT: LOSE (keep D0)**, on gate 2 only.

Exploratory, not part of the test: all 6 E1 false accepts are agent-written tests passing while 1-4 hidden tests fail
(b5-ical-fold x2, b5-f-returns-rma, b5-f-nps-survey, b5-f-tip-pool, b5-s-linediff). Finalize-on-budget fired in 1 run
(correct). All 6 occurred in the 70 pairs run after Addendum A (0/50 before; Fisher p = 0.04, uncorrected; confounded
with task subset and file system).
