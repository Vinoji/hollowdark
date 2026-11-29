"""Run a Python file inside the Hollowlight editor: ue_run.py <code.py>"""
import sys
from uemcp.remote_exec import RemoteExecutionClient, RemoteExecutionConfig

cfg = RemoteExecutionConfig.from_env()
cfg.project_name = "Hollowlight"
cfg.multicast_bind = "127.0.0.1"
client = RemoteExecutionClient(cfg)
client.connect()
try:
    res = client.run_command(open(sys.argv[1], encoding="utf-8").read())
    print(res.output_text())
    if not res.success:
        print("FAILED:", res.result)
finally:
    client.close()
