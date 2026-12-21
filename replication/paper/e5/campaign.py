import adapter,os,sys
from orchestrator import cli_bench as bench
original=bench.run_harness
def run(task,ws,model,mode):
    if os.environ.get("AO_E5")!="1":return original(task,ws,model,mode)
    strict='python3 -m pytest -q -p no:cacheprovider test_spec.py'
    old=bench.HARNESS_CHECK
    updated=dict(task,done_criteria=task['done_criteria']+
        ' Read solution.py and test_spec.py. Call record_plan before editing. Implement the entire specification, including boundary cases. Use write_file or edit_file on solution.py only. Check with '+strict+
        '. If a check fails, read the failure and fix the implementation before finishing. Do not claim success on skipped or empty tests.')
    try:
        bench.HARNESS_CHECK=strict
        return original(updated,ws,model,mode)
    finally:bench.HARNESS_CHECK=old
bench.run_harness=run
# Hidden tests are absent from this container. No placeholder pass is counted.
bench.grade=lambda ws,task:dict(ok=False,summary="pending external grading")
bench.main()
