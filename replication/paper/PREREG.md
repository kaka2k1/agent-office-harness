# code_blind7 — preregistration (frozen before any task exists and before the first run)

Date: 2026-12-11. Follows the code_blind6 verdict (E2 LOSE on FAR 5/120 and FRR 24.2 %; the tester's veto created 17
false rejects for 4 false accepts prevented; the control D0 itself had FAR 10/120) and review round 5 (ChatGPT +
Gemini + Claude, `docs/paper/review_r5_consensus.md`). Pursued under the user's standing optimisation goal; the user
approved the analogous code_blind6 run on 2026-12-10.

## Question

Does E3 (= E1 + spec-only tester in ADVISORY mode: failing tester tests are shown to the agent once, never a veto)
beat D0 on fresh tasks under acceptance-normalised reliability gates?

## Arms (identical except the listed flags)

- FIX = `AO_CLI_R7=0,AO_CLI_CHECK_DIGEST=1,AO_CLI_LS_EMPTY_DOT=1,AO_CLI_DEVNULL_OK=1`
- D0 = `FIX` (current default)
- E3 = `FIX,AO_CLI_LENGTH_RECOVERY_V2=1,AO_CLI_FINALIZE_ON_BUDGET=1,AO_CLI_ADV_TESTER=1,AO_CLI_ADV_TESTER_ADVISORY=1`
- Common: model `qwen4-unsloth:35b-a3b-iq4xs`, mode medium, `AO_CLI_TEMPERATURE=0`, `AO_CLI_SANDBOX=off`, num_ctx 16384,
  thinking off. Harness = code_blind6 harness + commit 8d37c20 (advisory switch; inert unless its flag is on).
- Backend as deployed (llama-server, MTP n=2, ctx 16k, `--parallel 1`, KV q8_0, `-ts 44,56`), shared with production
  traffic (stated threat, as in code_blind5/6). Workspaces on the root filesystem.

## Tasks and design (unchanged procedure)

- 40 new tasks: 20 bug-fix (`b7-`), 10 feature (`b7-f-`), 10 from-scratch (`b7-s-`), by four Sonnet agents from
  `BRIEF.md`, all code_blind1–6 topics excluded, themes assigned disjointly up front; cross-part overlaps replaced
  before freezing. Harness authors do not read `hidden_test` or `reference/` before the run.
- k = 3 seeds (42, 43, 44), 120 runs per arm; task-major interleaving; D0->E3 for seeds 42/44, E3->D0 for 43.

## Metrics

- accepted = `status == ok` and `verification_status == verified`; pass = hidden tests 100 %.
- Primary: accepted&pass rate; Δ = E3 − D0. FAR, FRR per arm over 120 runs. Cost and latency as before.
- Error share = FAR / accepted (per arm, pooled over runs).

## Gate change (decided now, prospectively; code_blind4–6 verdicts stand as reported)

The absolute FAR ≤ 3/120 gate conflates error propensity with acceptance volume: on code_blind6 the control failed it
(10/120) while its accepted runs were wrong 20.0 % of the time against 6.0 % for E2. Both external reviewers call a
switch principled only if prospective and with all prior LOSE verdicts kept; it is made here before any code_blind7
task exists.

## Hard gates (E3)

1. Receipt integrity: 0 accepted runs without a passing check after the last edit, 0 edits to pre-existing tests.
2. Error share(E3) ≤ 10 %.
3. Non-inferiority: one-sided 95 % upper bound of error share(E3) − error share(D0), by task-cluster bootstrap
   (10,000 resamples), ≤ +5 pp.
4. At least 50 accepted runs in E3.
5. FRR ≤ 20 % (≤ 24 of 120).
6. Median and P95 wall ≤ 125 % of D0.
Absolute FAR is reported as a secondary measure.

## Decision rule (unchanged apart from the gates)

- WIN: all hard gates AND (Δ ≥ +6 pp AND bootstrap CI lower bound > 0, OR Δ ≥ +4 pp AND tok / accepted&pass ≤ 85 % of D0).
- TIE-ON-QUALITY, CHEAPER: all hard gates AND |Δ| < 6 pp AND tok / accepted&pass ≤ 80 % of D0.
- LOSE: Δ < 0 with CI upper bound < 0, or any hard gate violated -> keep D0. Otherwise keep D0 (no claim).
- No re-runs, no task removal after the first run (except a reference failing `validate.py` on the run machine,
  excluded for both arms). Infrastructure aborts handled by a dated addendum before any completion run.

## Analysis

`analyze_cb7.py cb7_s42.json cb7_s43.json cb7_s44.json` (plumbing-tested on relabelled code_blind6 data, whose numbers
were already known) and `check_receipts.py` on the same files.

## Result (analysed 2026-12-14; run 2026-12-11 07:04–19:41 on ubuntu-ts, shared with production)

`analyze_cb7.py` on cb7_s42/43/44.json (all 240 runs present, no aborts, no re-runs, no task removed):

| arm | acc&pass | hidden pass | FAR | FRR | accepted | error share | tok / acc&pass | wall median / P95 |
|---|---|---|---|---|---|---|---|---|
| D0 | 30/120 (25.0 %) | 102 | 7 | 72 (60.0 %) | 37 | 18.9 % | 692k | 310 / 465 s |
| E3 | 94/120 (78.3 %) | 107 | 5 | 13 (10.8 %) | 99 | 5.1 % | 114k | 109 / 180 s |

- Δ accepted&pass = **+53.3 pp**, 95 % task-cluster bootstrap CI [+39.2, +66.7], sign-flip permutation p < 0.001.
- Gates: (1) receipts — 99 accepted E3 runs audited, 0 flagged; one E3 run (s44 b7-hexdump) has status ok but
  `unverified_no_tests`, so it is not accepted under the preregistered definition and is already counted as a false
  reject; (2) error share 5.1 % ≤ 10 %; (3) non-inferiority upper bound −3.0 pp ≤ +5 pp; (4) 99 ≥ 50 accepted;
  (5) FRR 10.8 % ≤ 20 %; (6) latency 35 % / 39 % of D0. All pass.
- tok / acc&pass E3/D0 = 16 %.
- **VERDICT: WIN (ship E3).** Absolute FAR (secondary): D0 7/120, E3 5/120 — under the old absolute gate (≤ 3/120) both
  arms would still fail; this verdict rests on the prospectively changed gate, as preregistered.
