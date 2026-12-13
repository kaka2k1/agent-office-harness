"""Unit tests for Phase 2 Q1 harness optimizations (all flag-gated, default OFF):
- Step 4: AO_CLI_SUCCESS_REPEAT_GUARD (+ AO_CLI_SUCCESS_REPEAT_N, default 3)
- Step 5: AO_CLI_LENGTH_FINISH_HYGIENE
"""
import pytest

from orchestrator.cli_agent import CliAgentRunner

CHECK = "python3 -m pytest -q -p no:cacheprovider"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.setenv("AO_CLI_SANDBOX", "off")
    for k in (
        "AO_CLI_SUCCESS_REPEAT_GUARD",
        "AO_CLI_SUCCESS_REPEAT_N",
        "AO_CLI_LENGTH_FINISH_HYGIENE",
        "AO_CLI_R9",
        "AO_CLI_LENGTH_RECOVERY",
        "AO_CLI_LENGTH_RECOVERY_V2",
        "AO_CLI_SUCCESS_REPEAT",
        "AO_CLI_FINALIZE_ON_BUDGET",
        "AO_CLI_COMPLETION_RECOVERY",
        "AO_CLI_R8",
        "AO_CLI_AUTO_FINALIZE",
    ):
        monkeypatch.delenv(k, raising=False)


def _calc(tmp_path, body="a - b"):
    (tmp_path / "calc.py").write_text(f"def add(a, b):\n    return {body}\n")
    (tmp_path / "test_calc.py").write_text("from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n")


def _call(name, **args):
    return {"message": {"content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]}}


def _vstatus(res):
    return next(
        (
            st.get("verification_status")
            for st in reversed((res.trace or {}).get("steps") or [])
            if isinstance(st, dict) and st.get("verification_status")
        ),
        None,
    )


PLAN = _call("record_plan", summary="fix add", steps=["fix calc.add", "run check"], target_files=["calc.py"])


def _run(tmp_path, caller, mode="medium", goal="Fix add in calc.py", check=CHECK, **kw):
    steps: list[str] = []
    state = {"planned": mode == "low"}

    def wrapped(messages, tools, cfg):
        if not state["planned"]:
            state["planned"] = True
            return PLAN
        return caller(messages, tools, cfg)

    res = CliAgentRunner(
        repo=tmp_path,
        mode=mode,
        model_caller=wrapped,
        model_name="m",
        check=check,
        trace_callback=steps.append,
        **kw,
    ).run(goal)
    return res, steps


# ---------------------------------------------------------------- Default OFF
def test_default_off_success_repeat_guard_unchanged(tmp_path):
    _calc(tmp_path)
    seen_contents: list[str] = []
    script = [
        _call("edit_file", path="calc.py", old_string="a - b", new_string="a + b"),
        _call("run_check", command=CHECK),
        _call("run_check", command=CHECK),
        _call("run_check", command=CHECK),
        _call("finish", summary="fixed add", verification=f"`{CHECK}` PASS"),
    ]
    idx = [0]

    def caller(messages, tools, cfg):
        seen_contents.extend(str(m.get("content") or "") for m in messages)
        i = idx[0]
        idx[0] += 1
        return script[i] if i < len(script) else {"message": {"content": ""}}

    res, steps = _run(tmp_path, caller)
    assert not any("[success-repeat-guard]" in s for s in steps)
    assert not any("[SUCCESS_REPEAT_GUARD]" in c for c in seen_contents)
    assert _vstatus(res) == "verified"


def test_default_off_length_finish_hygiene_unchanged(tmp_path):
    _calc(tmp_path)
    seen_contents: list[str] = []
    idx = [0]

    def caller(messages, tools, cfg):
        seen_contents.extend(str(m.get("content") or "") for m in messages)
        i = idx[0]
        idx[0] += 1
        if i == 0:
            return _call("edit_file", path="calc.py", old_string="a - b", new_string="a + b")
        if i in (1, 2):
            return {"message": {"content": "truncated..."}, "done_reason": "length"}
        return _call("finish", summary="fixed add", verification=f"`{CHECK}` PASS")

    res, steps = _run(tmp_path, caller)
    assert not any("[length-finish-hygiene]" in s for s in steps)
    assert not any("[LENGTH_FINISH_HYGIENE]" in c for c in seen_contents)


# ---------------------------------------------------------------- Step 4: AO_CLI_SUCCESS_REPEAT_GUARD
def test_success_repeat_guard_triggers_on_3x_identical_passing_calls(tmp_path, monkeypatch):
    monkeypatch.setenv("AO_CLI_SUCCESS_REPEAT_GUARD", "1")
    _calc(tmp_path)
    prompts_seen: list[str] = []
    script = [
        _call("edit_file", path="calc.py", old_string="a - b", new_string="a + b"),
        _call("run_check", command=CHECK),
        _call("run_check", command=CHECK),
        _call("run_check", command=CHECK),
        _call("finish", summary="fixed add", verification=f"`{CHECK}` PASS"),
    ]
    idx = [0]

    def caller(messages, tools, cfg):
        prompts_seen.append(str(messages[-1].get("content") or ""))
        i = idx[0]
        idx[0] += 1
        return script[i] if i < len(script) else {"message": {"content": ""}}

    res, steps = _run(tmp_path, caller)
    assert any("[success-repeat-guard] 3x identical successful run_check -> finish reminder" in s for s in steps)
    assert any("[SUCCESS_REPEAT_GUARD]" in p and "finish" in p for p in prompts_seen)
    assert _vstatus(res) == "verified"


def test_success_repeat_guard_does_not_trigger_on_2x_calls(tmp_path, monkeypatch):
    monkeypatch.setenv("AO_CLI_SUCCESS_REPEAT_GUARD", "1")
    _calc(tmp_path)
    script = [
        _call("edit_file", path="calc.py", old_string="a - b", new_string="a + b"),
        _call("run_check", command=CHECK),
        _call("run_check", command=CHECK),
        _call("finish", summary="fixed add", verification=f"`{CHECK}` PASS"),
    ]
    idx = [0]

    def caller(messages, tools, cfg):
        i = idx[0]
        idx[0] += 1
        return script[i] if i < len(script) else {"message": {"content": ""}}

    res, steps = _run(tmp_path, caller)
    assert not any("[success-repeat-guard]" in s for s in steps)
    assert _vstatus(res) == "verified"


def test_success_repeat_guard_does_not_trigger_when_outputs_differ(tmp_path, monkeypatch):
    monkeypatch.setenv("AO_CLI_SUCCESS_REPEAT_GUARD", "1")
    _calc(tmp_path, body="a + b")
    # Same tool + identical args, but command produces a different output on each call
    cmd = "python3 -c \"import pathlib; p=pathlib.Path('.cnt'); n=int(p.read_text())+1 if p.exists() else 1; p.write_text(str(n)); print('out', n)\""
    script = [
        _call("bash", command=cmd),
        _call("bash", command=cmd),
        _call("bash", command=cmd),
        _call("run_check", command=CHECK),
        _call("finish", summary="done", verification=f"`{CHECK}` PASS"),
    ]
    idx = [0]

    def caller(messages, tools, cfg):
        i = idx[0]
        idx[0] += 1
        return script[i] if i < len(script) else {"message": {"content": ""}}

    res, steps = _run(tmp_path, caller)
    assert not any("[success-repeat-guard]" in s for s in steps)
    assert _vstatus(res) == "verified"


def test_success_repeat_guard_respects_custom_threshold(tmp_path, monkeypatch):
    monkeypatch.setenv("AO_CLI_SUCCESS_REPEAT_GUARD", "1")
    monkeypatch.setenv("AO_CLI_SUCCESS_REPEAT_N", "2")
    _calc(tmp_path)
    script = [
        _call("edit_file", path="calc.py", old_string="a - b", new_string="a + b"),
        _call("run_check", command=CHECK),
        _call("run_check", command=CHECK),
        _call("finish", summary="fixed add", verification=f"`{CHECK}` PASS"),
    ]
    idx = [0]

    def caller(messages, tools, cfg):
        i = idx[0]
        idx[0] += 1
        return script[i] if i < len(script) else {"message": {"content": ""}}

    res, steps = _run(tmp_path, caller)
    assert any("[success-repeat-guard] 2x identical successful run_check -> finish reminder" in s for s in steps)
    assert _vstatus(res) == "verified"


# ---------------------------------------------------------------- Step 5: AO_CLI_LENGTH_FINISH_HYGIENE
def test_length_finish_hygiene_triggers_on_repeated_length_stops_when_verified(tmp_path, monkeypatch):
    monkeypatch.setenv("AO_CLI_LENGTH_FINISH_HYGIENE", "1")
    _calc(tmp_path)
    prompts_seen: list[str] = []
    idx = [0]

    def caller(messages, tools, cfg):
        prompts_seen.append(str(messages[-1].get("content") or ""))
        i = idx[0]
        idx[0] += 1
        if i == 0:
            # Auto-check runs after edit_file and produces a valid verification receipt
            return _call("edit_file", path="calc.py", old_string="a - b", new_string="a + b")
        if i in (1, 2):
            return {"message": {"content": "very long truncated prose..."}, "done_reason": "length"}
        return _call("finish", summary="Fixed add to return a + b.", verification=f"`{CHECK}` PASS")

    res, steps = _run(tmp_path, caller)
    assert any("[length-finish-hygiene]" in s and "consecutive_length=2" in s for s in steps)
    assert any(
        "[LENGTH_FINISH_HYGIENE]" in p and "finish" in p and "NO code blocks" in p
        for p in prompts_seen
    )
    assert _vstatus(res) == "verified"


def test_length_finish_hygiene_does_not_trigger_before_verification(tmp_path, monkeypatch):
    monkeypatch.setenv("AO_CLI_LENGTH_FINISH_HYGIENE", "1")
    _calc(tmp_path)
    idx = [0]

    def caller(messages, tools, cfg):
        i = idx[0]
        idx[0] += 1
        if i in (0, 1):
            # Repeated length stops BEFORE any verification receipt exists
            return {"message": {"content": "truncated..."}, "done_reason": "length"}
        if i == 2:
            return _call("edit_file", path="calc.py", old_string="a - b", new_string="a + b")
        return _call("finish", summary="fixed add", verification=f"`{CHECK}` PASS")

    res, steps = _run(tmp_path, caller)
    assert not any("[length-finish-hygiene]" in s for s in steps)
    assert _vstatus(res) == "verified"
