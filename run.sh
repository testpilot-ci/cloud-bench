#!/bin/bash
# run.sh NAME WORKLOAD TARGET starts the build workflow by hand in this
# repository, with one job on TARGET, and waits until it has ended. It adds
# the run's id and the time just before it was asked for to runs.txt, and
# prints the id. WORKLOAD is linux or go, the builds of benchtunnel's that
# the article times, or none for a job that only prints its first lines.
set -euo pipefail
cd "$(dirname "$0")"
repo=${REPO:-testpilot-ci/cloud-bench}
name=$1 workload=$2 target=$3
asked=$(date -u +%FT%T.%3NZ)
gh workflow run build.yml -R "$repo" -f name="$name" -f workload="$workload" -f target="$target"
for i in $(seq 60); do
  id=$(gh api "repos/$repo/actions/workflows/build.yml/runs?event=workflow_dispatch&created=>=${asked%.*}Z" \
    -q "[.workflow_runs[] | select(.display_title == \"$name\")][0].id // empty")
  [ -n "$id" ] && break; sleep 5
done
[ -n "$id" ] || { echo "run.sh: GitHub shows no run called $name" >&2; exit 1; }
echo "$name $id asked $asked" >> runs.txt
until [ "$(gh api "repos/$repo/actions/runs/$id" -q .status)" = completed ]; do sleep 20; done
echo "$id"
