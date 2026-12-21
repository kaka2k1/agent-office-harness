# Deterministic Verification-and-Commit Coding Agent Harness (`E3` / `E4_LEAN`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25494444.svg)](https://doi.org/10.5281/zenodo.25494444)

Archived replication package (commit `4c30e7d`): https://doi.org/10.5281/zenodo.25494444

Replication package and source code for the empirical software engineering study of deterministic verification-and-commit coding agent harnesses on local 30B–35B MoE models.

*(Note: For the end-user installable cross-platform CLI tool, see the separate repository [`kaka2k1/agent-office-cli`](https://github.com/kaka2k1/agent-office-cli).)*

## Repository Structure

| Path | Description |
|---|---|
| `orchestrator/cli_agent.py` | Core coding agent loop with bounded termination, loop phases, and verification receipts |
| `orchestrator/cli_e4_protocol.py` | Deterministic `E4_LEAN` verification-and-commit protocol with SHA-256 receipts and snapshot rollback |
| `orchestrator/cli_tools.py` | Lean tool schemas, transactional `compile()`-checked Python edits (`TxEdit`), and `bwrap` sandbox execution |
| `orchestrator/safeguard.py` | Pre-dispatch prompt-injection and destructive-action safeguard |
| `bench/q1_eval/` | Non-deterministic 2×2 and public benchmark evaluation harnesses (`run_nondet_2x2.py`, `run_public_bench.py`) |
| `bench/ext_harness/run_bench.py` | Paired external harness comparison runner (`Agent Office` vs `jcode` and `dsh`) |
| `replication/` | Human audit sheet (`human_audit_sheet.csv`), replication notes, and packaging script |
| `tests/` | Unit test suite (`test_e4_protocol.py`, `test_harness_q1_opts.py`, `test_safeguard*.py`) |

## Paper replication data (EMSE submission)

| Path | Description |
|---|---|
| `replication/paper/` | Data and scripts behind every table: run-level CSVs, holdout task sets with preregistrations (`cb4`–`cb8/PREREG.md`), audits, paired MBPP/HumanEval study (`paired/`), C1 results (`c1/`); `python3 reproduce.py` re-derives `expected.txt` |
| `bench/confirm/` | Preregistered confirmatory study C1 (150 fresh MBPP tasks graded with MBPP+, 3 models × 5 policies, 2,250 runs): `PLAN.md` (frozen plan + amendments), task preparation, grader, queue and `report.py` |

Preregistration commits (in the authors' development repository, cited in the paper): code_blind4 `2ef0b66`, code_blind5 `e40d66c`, code_blind6 `9f029c0`, code_blind7 `96081c4`, code_blind8 `e6aa5d6`, C1 `50924f0`. The frozen protocol texts are included here under `replication/paper/cb*/PREREG.md` and `bench/confirm/PLAN.md`.

## Quick Verification

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q tests/
```

## Enabling `E4_LEAN`

```bash
export AO_CLI_E4_PROTOCOL=1
export AO_CLI_LEAN_TOOLS=1
export AO_CLI_TX_EDIT=1
export AO_CLI_SUCCESS_REPEAT_GUARD=1
export AO_CLI_LENGTH_FINISH_HYGIENE=1
```
