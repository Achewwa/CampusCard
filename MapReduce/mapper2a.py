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
    if not (START <= date_str <= END):
        continue

    # per-user per-action count
    print(f'UOP\t{user}\t{action}\t1')
    # per-user total count
    print(f'UTOTAL\t{user}\tALL\t1')
