#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

rm -rf MapReduce/out_2a MapReduce/out_2b

# Job A
hadoop jar "$HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-"*.jar \
  -files MapReduce/mapper2a.py,MapReduce/reducer2a.py \
  -input MapReduce/user_operation_log.txt \
  -output MapReduce/out_2a \
  -mapper "python3 mapper2a.py" \
  -reducer "python3 reducer2a.py"

# Job B (Top10: force single reducer)
hadoop jar "$HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-"*.jar \
  -D mapreduce.job.reduces=1 \
  -files MapReduce/mapper2b.py,MapReduce/reducer2b.py \
  -input MapReduce/out_2a \
  -output MapReduce/out_2b \
  -mapper "python3 mapper2b.py" \
  -reducer "python3 reducer2b.py"

cat MapReduce/out_2b/part-00000
