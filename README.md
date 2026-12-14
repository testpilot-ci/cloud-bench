# cloud-bench

Timed builds of the Linux kernel 6.12.1 and Go 1.23.4, made with [benchtunnel](https://github.com/testpilot-ci/benchtunnel). Each run in [Actions](https://github.com/testpilot-ci/cloud-bench/actions) is one build on the machine that `runs-on` asked for, with its times and its log.

| File | What it does |
|---|---|
| `.github/workflows/build.yml` | the job |
| `run.sh` | starts one run by hand and waits for it to end |
| `collect.py` | reads each run’s times back from GitHub |
| `report.py` | sums them up |
| `runs.csv` | every job’s times, kept here as GitHub deletes logs after 90 days |

It needs `gh` and Python.

```sh
REPO=you/cloud-bench ./run.sh kernel-1 linux ubuntu-24.04
REPO=you/cloud-bench ./collect.py runs.txt runs.csv
./report.py runs.csv
```
