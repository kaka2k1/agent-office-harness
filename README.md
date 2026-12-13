# Deterministic Verification-and-Commit Coding Agent Harness (`E3` / `E4_LEAN`)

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
