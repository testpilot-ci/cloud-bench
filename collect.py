#!/usr/bin/env python3
"""collect.py RUNS OUT.csv [MACHINES...] reads every run named in RUNS, the
lines that run.sh writes, from GitHub with gh, and writes a row for each job.

Times are GitHub's own, in whole seconds, but for asked, which is the clock
of the computer that ran run.sh just before it asked GitHub for the run. Each
MACHINES file is what testpilot cloud status CLOUD --machines --json printed,
and gives the cost of each machine as Testpilot Cloud counts it. A job on
GitHub's own runner has no cost here."""
import csv, json, os, re, subprocess, sys, time
from datetime import datetime

repo = os.environ.get("REPO", "testpilot-ci/cloud-bench")


def gh(path, raw=False):
    # A job's log can take a little while after its end to be there.
    for wait in (0, 10, 30, 60):
        time.sleep(wait)
        got = subprocess.run(["gh", "api", path], capture_output=True, text=True)
        if got.returncode == 0:
            break
    got.check_returncode()
    return got.stdout if raw else json.loads(got.stdout)


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


cost = {}
for f in sys.argv[3:]:
    for line in open(f):
        m = json.loads(line)
        if "machine" in m:
            cost[m["machine"]] = m.get("cost", "")
rows = []
for line in open(sys.argv[1]):
    name, run, _, asked = line.split()
    r = gh(f"repos/{repo}/actions/runs/{run}")
    if r["status"] != "completed":
        continue
    for j in gh(f"repos/{repo}/actions/runs/{run}/jobs")["jobs"]:
        log = gh(f"repos/{repo}/actions/jobs/{j['id']}/logs", raw=True)
        res = next((json.loads(m) for m in re.findall(r'(\{"workload".*\})', log)), {})
        cpu = re.search(r"model name\s*:\s*(.+)", log)
        mem = re.search(r"Mem:\s+(\d+)", log)
        first = t(j["steps"][0]["started_at"])
        rows.append({
            "series": name.rsplit("-", 1)[0], "run": run, "job": j["id"], "url": j["html_url"],
            "target": j["labels"][0], "machine": j["runner_name"], "conclusion": j["conclusion"],
            "workload": res.get("workload", ""), "cores": res.get("cores", ""),
            "cpu": cpu.group(1).strip() if cpu else "", "memory_mb": mem.group(1) if mem else "",
            "asked": asked, "run_created": r["created_at"], "queued": j["created_at"],
            "first_line": j["steps"][0]["started_at"], "completed": j["completed_at"],
            "wait_s": round((first - t(j["created_at"])).total_seconds()),
            "to_end_s": round((t(j["completed_at"]) - t(asked)).total_seconds()),
            "build_s": res.get("seconds", ""),
            "cost": cost.get(j["runner_name"], ""),
        })
w = csv.DictWriter(open(sys.argv[2], "w", newline=""), fieldnames=list(rows[0]))
w.writeheader()
w.writerows(rows)
