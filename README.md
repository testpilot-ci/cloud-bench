# cloud-bench

The runs behind the numbers in [Testpilot Cloud is generally available](https://testpilot.ci/blog/testpilot-cloud-is-generally-available.html). Every run is in this repository’s [Actions](https://github.com/testpilot-ci/cloud-bench/actions), with its log.

Each run is one job that builds the Linux kernel 6.12.1 or Go 1.23.4 with [benchtunnel](https://github.com/testpilot-ci/benchtunnel), on the machine that `runs-on` asks for. Labels such as `testpilot-g2` are the test setups of Testpilot Cloud that I ran them on, one in each cloud. `ubuntu-24.04` is GitHub’s own runner.

| File | What it does |
|---|---|
| `.github/workflows/build.yml` | the job, which starts by hand, or on a push to main |
| `run.sh` | starts one run and waits for it to end |
| `collect.py` | reads each run’s times back from GitHub, with what each machine cost |
| `report.py` | sums them up and draws the article’s chart and its table of every run |

It needs `gh` and Python. To run it on your own machines, fork it, and give `run.sh` your own label.

```sh
REPO=you/cloud-bench ./run.sh kernel-1 linux my-label
REPO=you/cloud-bench ./collect.py runs.txt runs.csv
```

Jobs here start only by hand or on a push to main, and never from a pull request.
