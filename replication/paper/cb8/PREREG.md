# code_blind8 — preregistration (frozen before any task exists and before the first run)

Date: 2026-12-14. Follows the code_blind7 verdict (E3 WIN, shipped as the CLI default in b6acf59) and a failure analysis
of the 18 E3 errors on code_blind7 (exploratory; code_blind7 is now a development set, never a holdout again):

- 12 of 13 false rejects stopped at the loop cap with correct code; in e.g. b7-tlv-packets the configured check was green
  after the last edit, but a later failing check (the advisory tester's own tests) cleared `last_check_passed`, so the
  green-receipt finalize never fired -> `AO_CLI_LOOPCAP_RECHECK` (5118565).
- 4 of 5 false accepts broke one explicitly stated rule (an error condition or a never/still rule) that the tester's free
  choice of 5 tests missed -> `AO_CLI_ADV_CLAUSES` (b435293): the tester is given the task's rule clauses and writes one
  test per clause first, up to 10 tests. Still advisory, never a veto (when still failing at finish, 14 of 15 accepted
  E3 runs on code_blind7 were correct).

The user asked on 2026-12-14 to carry out the whole optimisation plan ("oke làm hết cho tôi"), including this holdout.

## Question

Does E5 (= E3 + AO_CLI_LOOPCAP_RECHECK + AO_CLI_ADV_CLAUSES) beat E3 (the current CLI default) on fresh tasks?

## Arms (identical except the listed flags)

- FIX = `AO_CLI_R7=0,AO_CLI_CHECK_DIGEST=1,AO_CLI_LS_EMPTY_DOT=1,AO_CLI_DEVNULL_OK=1`
- E3 = `FIX,AO_CLI_LENGTH_RECOVERY_V2=1,AO_CLI_FINALIZE_ON_BUDGET=1,AO_CLI_ADV_TESTER=1,AO_CLI_ADV_TESTER_ADVISORY=1` (control)
- E5 = `E3,AO_CLI_LOOPCAP_RECHECK=1,AO_CLI_ADV_CLAUSES=1`
- Harness = committed tree b435293 (git archive into `~/agent_office_phong/ao_r10` on ubuntu-ts; uncommitted work of other
  sessions is not included). Both arms run the same code, so differences from the code_blind7 harness affect both arms.
- Common: model `qwen4-unsloth:35b-a3b-iq4xs`, mode medium, `AO_CLI_TEMPERATURE=0`, `AO_CLI_SANDBOX=off`, num_ctx 16384,
  thinking off; backend as deployed (llama-server, MTP n=2, ctx 16k, `--parallel 1`, KV q8_0, `-ts 44,56`), shared
  with production traffic (stated threat, as before).

## Tasks and design (unchanged procedure)

- 40 new tasks: 20 bug-fix (`b8-`), 10 feature (`b8-f-`), 10 from-scratch (`b8-s-`), by four Sonnet agents from
  `BRIEF.md` with themes assigned disjointly up front; all code_blind1–7 topics excluded. Harness authors do not read
  `hidden_test` or `reference/` before the run.
- k = 3 seeds (42, 43, 44), 120 runs per arm; task-major interleaving; E3->E5 for seeds 42/44, E5->E3 for 43.

## Metrics and hard gates (E5), as for code_blind7

accepted = `status == ok` and `verification_status == verified`; pass = hidden tests 100 %; error share = FAR / accepted.

1. Receipt integrity: 0 accepted runs without a passing check after the last edit, 0 edits to pre-existing tests.
2. Error share(E5) ≤ 10 %.
3. Non-inferiority: one-sided 95 % upper bound of error share(E5) − error share(E3), task-cluster bootstrap, ≤ +5 pp.
4. At least 50 accepted runs in E5.
5. FRR ≤ 20 %.
6. Median and P95 wall ≤ 125 % of E3.

## Decision rule (unchanged)

- WIN: all hard gates AND (Δ ≥ +6 pp AND bootstrap CI lower bound > 0, OR Δ ≥ +4 pp AND tok / accepted&pass ≤ 85 % of E3).
- TIE-ON-QUALITY, CHEAPER: all hard gates AND |Δ| < 6 pp AND tok / accepted&pass ≤ 80 % of E3.
- LOSE: Δ < 0 with CI upper bound < 0, or any hard gate violated -> keep E3. Otherwise keep E3 (no claim).
- Stated in advance: the expected gain is modest (at most the 13 + 5 E3 errors seen on code_blind7, about 15 pp), so
  NO CLAIM is a likely outcome; it means E3 stays the default.
- No re-runs, no task removal after the first run (except a reference failing `validate.py` on the run machine,
  excluded for both arms). Infrastructure aborts handled by a dated addendum before any completion run.

## Analysis

`analyze_cb8.py cb8_s42.json cb8_s43.json cb8_s44.json` (plumbing-tested on relabelled code_blind7 data) and
`check_receipts.py` on the same files.

## Addendum 1 (2026-12-14, after task authoring, before the first run)

- 40 tasks written by four Sonnet agents (pA logistics/retail bug-fix, pB science/units bug-fix, pC media/sports/travel
  features, pD from-scratch algorithms); 12 hard; `validate.py` ALL OK locally. `tasks.jsonl` sha256 prefix 77ed68d1f4e895bf.
- Topic proximity noted by the pA author and checked by me: b8-refund-prorate (order-level discount proration in cents,
  cumulative partial returns) partly overlaps b5-f-returns-rma (restocking fees, return windows); b8-multibuy (pooled
  "N for price" / "cheapest free" deals) is distinct from b3-f-cart-coupons and b6-s-basket-rules. Both kept; the overlap
  affects both arms equally.
- No task id or module name repeats code_blind1-7.
