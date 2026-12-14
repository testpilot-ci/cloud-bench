#!/usr/bin/env python3
"""report.py runs.csv sums up the runs that collect.py wrote, for the launch
article. It prints the middle, fewest and most of each measure for each group,
then the article's chart as one line of SVG, then every run as a table.

A group is a run's name without its number, such as g8-linux. The first
letter is where it ran (g Google Cloud, w AWS, a Azure, gh GitHub's own
runner), and then come the cores asked for and the build."""
import csv
import re
import statistics
import sys
from collections import defaultdict

OURS, GITHUB = "#1a6aeb", "#0fbf3e"
NAMES = {"gh": "GitHub", "g": "Google Cloud", "w": "AWS", "a": "Azure"}


def where(series):
    return "gh" if series.startswith("gh") else series[0]


def span(s):
    return f"{s / 60:.1f} min" if s >= 120 else f"{s:.0f} s"


# Only the measured groups, and not a run made to try the workflow.
rows = [r for r in csv.DictReader(open(sys.argv[1])) if re.fullmatch(r"(gh|[gwa]\d)-(linux|go)", r["series"])]
groups = defaultdict(list)
for r in rows:
    groups[(r["series"], r["workload"])].append(r)


def ok(series, workload, m):
    return [float(r[m]) for r in groups[(series, workload)] if r["conclusion"] == "success" and r[m]]


for (series, workload), g in sorted(groups.items()):
    good = [r for r in g if r["conclusion"] == "success"]
    print(f"{series} {workload} runs {len(g)}, failed {len(g) - len(good)}")
    for m in ("wait_s", "build_s", "to_end_s", "cost"):
        v = ok(series, workload, m)
        if v:
            say = (lambda x: f"${x:.3f}") if m == "cost" else span
            print(f"  {m:9} {say(statistics.median(v))}, {say(min(v))} to {say(max(v))}")


def text(x, y, s, size=15, fill="var(--mute)", anchor="start", weight=""):
    w = f' font-weight="{weight}"' if weight else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w}>{s}</text>'


def bar(y, label, value, top, colour):
    return (text(0, y + 20, label) + f'<rect x="176" y="{y}" width="380.0" height="30" rx="6" fill="var(--panel2)"/>'
            f'<rect x="176" y="{y}" width="{380 * value / top:.1f}" height="30" rx="6" fill="{colour}"/>'
            + text(570, y + 20, span(value), 16, "var(--ink)", weight="600"))


# The chart. The kernel's whole time, from asking for the run to the job's
# end, on GitHub's runner and on each cloud's 8 cores.
bars = [(s, NAMES[where(s)], GITHUB if s == "gh" else OURS) for s in ("gh", "g8", "w8", "a8") if (s + "-linux", "linux") in groups]
values = [statistics.median(ok(s + "-linux", "linux", "to_end_s")) for s, _, _ in bars]
top = max(values)
parts = [text(0, 22, "Building the Linux kernel, start to end", 18, "var(--ink)", weight="600")]
for i, ((_, name, colour), value) in enumerate(zip(bars, values)):
    parts.append(bar(38 + 40 * i, name, value, top, colour))
h = 38 + 40 * len(bars) + 4
print(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {h}" role="img" aria-label="Building the Linux kernel, start to end" '
      f'font-family="Geist,system-ui,sans-serif" fill="none" stroke-linecap="round" stroke-linejoin="round">{"".join(parts)}</svg>')


# Every run, a row for each group with its runs in the order they ran.
def order(item):
    (series, workload), _ = item
    w = where(series)
    return ["gh", "g", "w", "a"].index(w), -int(series[len(w)] if w != "gh" else 9), workload != "linux"


def row(series, workload, g):
    g = sorted(g, key=lambda r: r["asked"])
    wait = ", ".join(r["wait_s"] for r in g)
    build = ", ".join(f"{float(r['build_s']):.1f}" for r in g if r["build_s"])
    end = ", ".join(r["to_end_s"] for r in g)
    cost = ", ".join(f"{float(r['cost']):.4f}" for r in g if r["cost"])
    links = " ".join(f"[{n}]({r['url']})" for n, r in enumerate(g, 1))
    job = "Linux kernel" if workload == "linux" else "Go"
    return f"| {NAMES[where(series)]} | {g[0]['cores']} | {job} | {wait} | {build} | {end} | {cost} | {links} |"


print('\n<div class="runs" tabindex="0" role="region" aria-label="Every run" markdown="1">\n')
print("| Where | Cores | Job | Wait, s | Build, s | Start to end, s | Cost, $ | Runs |\n|---|---|---|---|---|---|---|---|")
for (series, workload), g in sorted(groups.items(), key=order):
    print(row(series, workload, g))
print("\n</div>")
