import adapter
from orchestrator import cli_bench
# No reference or withheld test is mounted in the generation container.
cli_bench.grade=lambda ws,task:dict(ok=False,summary="pending isolated grading")
cli_bench.main()
