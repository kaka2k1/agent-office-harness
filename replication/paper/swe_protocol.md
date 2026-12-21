# swebench_cmp — Agent Office CLI vs mini-SWE-agent on SWE-bench Verified (frozen before any instance is run)

Date: 2026-12-17. User request: "chạy thêm SWE-bench Verified" (answers the Q1-review must-fix "public benchmark").

## Question
On real repository issues (SWE-bench Verified), with the same local model, how often does the shipped Agent Office CLI
default (E3) resolve an issue, compared with mini-SWE-agent, the reference minimal agent of the SWE-bench authors?

## Instances
- Dataset `princeton-nlp/SWE-bench_Verified` (500 instances, test split, data files only).
- Subset: 50 instances drawn uniformly at random without replacement, `random.Random(20261217).sample(sorted(ids), 50)`,
  written to `instances.txt` before any run. Rationale: one shared GPU; 50 x 2 arms fits about one day.
- No instance is removed after drawing except documented infrastructure failures (image pull/eval harness error),
  recorded in a dated addendum before outcome analysis.

## Arms (same model and server for both)
- Model `qwen4-unsloth:35b-a3b-iq4xs` on the ubuntu llama-server (OpenAI-compatible), temperature 0, context 16,384,
  thinking off — the configuration of all holdouts.
- A = Agent Office CLI at harness commit used for r15 (shipped E3 default flags as in code_blind8), mode `medium`,
  bash commands executed inside the instance's official SWE-bench image via `AO_CLI_EXEC_DOCKER` (repo bind-mounted
  at /testbed, conda env `testbed`), file tools on the host copy of /testbed. Prompt = fixed template + problem
  statement (`prompt_ao.txt`). No hints, no test names, no gold patch.
- B = mini-SWE-agent 2.4.6, its stock `swebench` config (docker environment, same images), model via litellm
  OpenAI-compatible endpoint; cost tracking disabled (local model).
- Common budget: 1,800 s wall per instance per arm (outer timeout; the workspace diff at timeout is graded). One run
  per instance per arm. Arm order alternates by instance index (A first on even, B first on odd).
- Patches: `git diff` of the final workspace against the base commit, excluding files touched by the instance's
  `test_patch` (the evaluator applies those itself).

## Grading
Official `swebench.harness.run_evaluation` (swebench 5.0.2) with the prebuilt `swebench` images; resolved = all
FAIL_TO_PASS and PASS_TO_PASS tests pass. Empty or non-applying patch = unresolved.

## Metrics and decision
- Primary: resolved rate per arm; paired difference A − B with task-cluster bootstrap 95 % CI (10,000 resamples,
  seed 0) and exact McNemar on discordant instances.
- "Agent Office better": Δ ≥ +6 pp and CI lower bound > 0; "mini-SWE-agent better": Δ ≤ −6 pp and CI upper bound < 0;
  otherwise "no clear difference" (likely at n = 50). Report tokens, wall time, empty-patch and timeout counts.
- This is an external-validity check, labelled exploratory in the paper; it does not change E3.

## Threats (stated in advance)
Single model, single seed, 50 of 500 instances; 16k context is small for large repositories (both arms share it);
Agent Office was not tuned on SWE-bench; mini-SWE-agent's stock prompts target frontier models. The GPU is shared:
runs start only after the CLI matrix round r15 finishes, and the matrix autopilot is held while this runs.

## Security (checked before download, 17/12)
swebench 5.0.2 and mini-swe-agent 2.4.6 from PyPI (official SWE-bench org, MIT); litellm pinned to a version other
than the compromised 1.82.7/1.82.8; dataset = parquet only; images only from the official `swebench` Docker Hub
namespace, removed after each instance. Isolated venv on ubuntu; no other user's containers or images are touched.

## Addendum A1 (17/12/2026 13:30, before any outcome was seen)
Infra fault: `swebench 5.0.2`'s `run_evaluation` has no `--namespace` flag (it reads the image name from the dataset),
so evaluation of instances 1–2 errored out before running. Fix: drop the flag. The agent runs of those instances are
NOT repeated; their stored predictions are evaluated after the fix. No other change (prompt, modes, budgets, models).
Observation logged for transparency, not acted on: on instance 1 arm A used its whole medium-mode turn budget
(25 calls) exploring and finished with a plan and no edit; this is the pre-registered configuration and is kept.

## Addendum A2 (17/12/2026 18:10, before any non-empty patch outcome was seen)
Infra fault: `swebench 5.0.2`'s `run_evaluation` requires the v5 dataset schema (`image`, `eval_script`, `log_parser`,
`eval_type`) provided by `-d SWE-bench/SWE-bench_Verified`, whereas `run_all.sh` passed
`-d princeton-nlp/SWE-bench_Verified`. Consequently `make_test_spec` raised `KeyError: 'image'` on every non-empty
patch (25/50 instances in Arm A and 25/50 in Arm B; empty patches short-circuited before `make_test_spec`).
Fix: evaluate the already-saved `preds_A.jsonl` and `mini_out/preds.json` with official `swebench.harness.run_evaluation`
using `-d SWE-bench/SWE-bench_Verified` (pulling each required image and removing it after both arms are graded).
ZERO agent runs are repeated; no predictions, prompts, modes, budgets, or models are changed.
