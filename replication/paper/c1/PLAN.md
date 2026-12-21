# C1 — preregistered confirmatory replication of the paired component checks
Frozen 2026-12-21 (Asia/Ho_Chi_Minh) before any C1 generation. Written after the exploratory paired study (bench/paired, 37 tasks) was fully graded; its results motivated the hypotheses below. No C1 output has been generated or inspected.

## Tasks
Exclude all 185 identifiers in used.ids (E5, E6, E6 follow-up, overnight E9/E10, paired). From the frozen E5 shuffle (pool.json, seed 20261220) keep the remaining items in order. MBPP items need an EvalPlus MBPP+ v0.2.0 suite (OriginFmt, sha256 7a5aec54...). validate_c1.py, run once in a network-isolated container, keeps an item if the reference passes the public, withheld and (MBPP) MBPP+ suites and the stub fails all of them. Take all eligible fresh HumanEval items (at most 10) and the first 150 eligible MBPP items. split.py writes tasks.jsonl and eval.ids. MBPP+ inputs replace numpy with a pure-Python shim for allclose; the shim is part of the frozen oracle.

## Runs
Models llama3.1:8b, mistral-nemo:12b, gemma3:12b (same Ollama digests as the paired study), seed 43, temperature 0, one run per model x task x policy. Earlier runs show seeds 43 and 44 produce identical outcomes, so tasks, not seeds, are the unit of replication. Policies and code are byte-identical to bench/paired: D0, P (D0 rescored with changed file + public tests), R, E6, G, E7. Only paths and the grader (extra MBPP+ suite) change.

## Outcomes
Primary: strict accepted pass = accepted AND withheld suite passes AND MBPP+ suite passes (when present).
Secondary: accepted pass with the original withheld suite only; hidden pass; false accept = accepted AND strict failure; false reject = strict pass AND not accepted; input+output tokens; wall time. All reported per model and per benchmark.

## Confirmatory hypotheses (pooled over the three models)
Unit = task; resample the 160 tasks with replacement keeping all three models (10,000 draws, RNG seed 20261221). Rates use 3 x 160 = 480 runs per policy.
- H1 repair: strict accepted pass rate R - P > 0.
- H2 direct synthesis: E7 - R > -5 percentage points (non-inferiority).
- H3 assertion probe: false-accept rate E6 - R < 0.
One-sided bootstrap p = share of draws with the difference on the null side of its bound. Holm across H1-H3, family alpha 0.05. Also report two-sided 95% percentile intervals. Everything else is descriptive.

## Rules
No retuning, model selection or task replacement after this file is frozen. Keep every run. A run with an infrastructure error (HTTP 5xx, model timeout, container failure) may be regenerated once; report the count. Withheld suites are mounted only in the grading container. Stop after one pass of queue. Report negative results as they are.

## Freeze record
validate_c1.py selected 150 MBPP items; none of the 10 unused HumanEval items passed the reference/stub checks, so C1 contains no HumanEval task. Content check against the 185 used items (normalised prompt similarity > 0.9) found one identical prompt: mb71 (comb_sort) vs used mb141 (pancake_sort); different function, tests and algorithm, so retained. A sensitivity analysis without mb71 will be reported.
Infrastructure amendment 2026-12-21 13:30, before any graded output: the first launch loaded llama3.1:8b mostly on CPU because the production qwen4 server had woken and held both GPUs. That partial, ungraded output (2 tasks) was deleted and the queue now waits until each model is 100% GPU-resident before generating (infra.log records waits). Policies, tasks, oracle and analysis are unchanged.
Infrastructure amendment 2026-12-21 16:25, during Gemma E7 generation: Ollama returned HTTP 500 for task mb237 on every attempt (generation cancelled after ~13 s; deterministic at temperature 0; 3 client retries x 3 unit restarts). Following the earlier handling of a deterministic HTTP 500 (E6 evaluation, Mistral HumanEval 39), the run is recorded as a failed generation (stub code, not accepted, infra_error field) and kept in all denominators; a sensitivity analysis without mb237 is reported. This note is kept in Git; the remote copy of PLAN.md keeps its frozen hash so the running queue's manifest check is unchanged.
