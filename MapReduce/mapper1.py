import sys

START = '2025/12/14'
END = '2025/12/21'

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue

    parts = line.split()
    if len(parts) < 4:
        continue

    date_str, time_str, user, action = parts[:4]
    if START <= date_str <= END:
        print(f'{action}\t1')
