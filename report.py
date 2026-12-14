#!/usr/bin/env python3
"""Sums up the runs behind the launch article, and draws its chart.

    ./launch.py ../blog/data/testpilot-cloud-is-generally-available.csv \
        ../blog/data/compiling-linux-3x-faster-than-github-actions.csv

The first file has one row for each job that Testpilot Cloud ran, as
collect.py wrote it. The second is the first article's, whose 15
kernel builds on GitHub's free runner with 4 cores stand for GitHub here.
It prints the middle, fewest and most of each measure for each group, and
then the chart as one line of SVG, and every run as a table.
"""
import csv
import statistics
import sys
from collections import defaultdict

OURS, GITHUB = "#1a6aeb", "#0fbf3e"


def span(s):
    return f"{s / 60:.1f} min" if s >= 120 else f"{s:.0f} s"


def summary(v):
    return f"{span(statistics.median(v))} ({span(min(v))} to {span(max(v))})"


rows = list(csv.DictReader(open(sys.argv[1])))
groups = defaultdict(list)
for r in rows:
    groups[(r["series"], r["workload"])].append(r)
for (series, workload), g in sorted(groups.items()):
    ok = [r for r in g if r["conclusion"] == "success"]
    print(f"{series} {workload} runs {len(g)}, failed {len(g) - len(ok)}")
    for m in ("wait_s", "build_s", "to_end_s", "cost"):
        v = [float(r[m]) for r in ok if r[m]]
        if v:
            say = (lambda x: f"${x:.3f}") if m == "cost" else span
            print(f"  {m:14} {say(statistics.median(v))}, {say(min(v))} to {say(max(v))}")
github = [float(r["seconds"]) for r in csv.DictReader(open(sys.argv[2]))
          if r["workload"] == "linux" and r["where"] == "github" and r["cores"] == "4"]
print(f"github linux 4 cores, build alone: {len(github)} runs, {summary(github)}")


def text(x, y, s, size=15, fill="var(--mute)", anchor="start", weight=""):
    w = f' font-weight="{weight}"' if weight else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w}>{s}</text>'


def bar(y, label, value, top, colour):
    return (text(0, y + 20, label) + f'<rect x="176" y="{y}" width="380.0" height="30" rx="6" fill="var(--panel2)"/>'
            f'<rect x="176" y="{y}" width="{380 * value / top:.1f}" height="30" rx="6" fill="{colour}"/>'
            + text(570, y + 20, span(value), 16, "var(--ink)", weight="600"))


# The chart. GitHub's build alone, against the whole time from a push to the
# job's end on each cloud's 8 cores, which holds the wait for a new machine.
clouds = [(s, c) for s, c in (("g8", "Google Cloud"), ("w8", "AWS"), ("a8", "Azure")) if (s + "-linux", "linux") in groups]
values = [statistics.median(github)] + [statistics.median(float(r["to_end_s"]) for r in groups[(s + "-linux", "linux")] if r["conclusion"] == "success") for s, _ in clouds]
top = max(values)
parts = [text(0, 22, "Building the Linux kernel", 18, "var(--ink)", weight="600"),
         bar(38, "GitHub, the build", values[0], top, GITHUB)]
for i, (_, name) in enumerate(clouds):
    parts.append(bar(78 + 40 * i, f"{name}, all of it", values[i + 1], top, OURS))
h = 78 + 40 * len(clouds) + 4
print(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {h}" role="img" aria-label="Building the Linux kernel" '
      f'font-family="Geist,system-ui,sans-serif" fill="none" stroke-linecap="round" stroke-linejoin="round">{"".join(parts)}</svg>')

# Every run, as a table in markdown for the end of the article, a row for
# each group with its runs in the order they ran.
names = {"g": "Google Cloud", "w": "AWS", "a": "Azure"}


def order(item):
    (series, workload), _ = item
    return "gwa".index(series[0]), -int(series[1]), workload != "linux"


def row(series, workload, g):
    g = sorted(g, key=lambda r: r["asked"])
    wait = ", ".join(r["wait_s"] for r in g)
    build = ", ".join(f"{float(r['build_s']):.1f}" for r in g)
    end = ", ".join(r["to_end_s"] for r in g)
    cost = ", ".join(f"{float(r['cost']):.4f}" for r in g if r["cost"])
    links = " ".join(f"[{n}]({r['url']})" for n, r in enumerate(g, 1))
    job = "Linux kernel" if workload == "linux" else "Go"
    return f"| {names[series[0]]} | {g[0]['cores']} | {job} | {wait} | {build} | {end} | {cost} | {links} |"


print('\n<div class="runs" tabindex="0" role="region" aria-label="Every run" markdown="1">\n')
print("| Cloud | Cores | Job | Wait, s | Build, s | Push to end, s | Cost, $ | Runs |\n|---|---|---|---|---|---|---|---|")
for (series, workload), g in sorted(groups.items(), key=order):
    print(row(series, workload, g))
print("\n</div>")
