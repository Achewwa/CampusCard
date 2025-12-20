import sys

cur_key = None
cur_sum = 0

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue

    key, val = line.split('\t', 1)
    val = int(val)

    if cur_key is None:
        cur_key = key
        cur_sum = val
    elif key == cur_key:
        cur_sum += val
    else:
        print(f'{cur_key}\t{cur_sum}')
        cur_key = key
        cur_sum = val

if cur_key is not None:
    print(f'{cur_key}\t{cur_sum}')
