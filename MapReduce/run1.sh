#!/usr/bin/env bash
set -euo pipefail

# 进入项目根目录（假设脚本在 MapReduce/ 下）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

rm -rf MapReduce/out_1

hadoop jar "$HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-"*.jar \
  -files MapReduce/mapper1.py,MapReduce/reducer1.py \
  -input MapReduce/user_operation_log.txt \
  -output MapReduce/out_1 \
  -mapper "python3 mapper1.py" \
  -reducer "python3 reducer1.py"

cat MapReduce/out_1/part-00000
