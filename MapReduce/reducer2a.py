import sys

cur_key = None
cur_sum = 0

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue

    parts = line.split('\t')
    if len(parts) != 4:
        continue

    kind, user, action, val = parts
    val = int(val)
    key = (kind, user, action)

    if cur_key is None:
        cur_key = key
        cur_sum = val
    elif key == cur_key:
        cur_sum += val
    else:
        print(f'{cur_key[0]}\t{cur_key[1]}\t{cur_key[2]}\t{cur_sum}')
        cur_key = key
        cur_sum = val

if cur_key is not None:
    print(f'{cur_key[0]}\t{cur_key[1]}\t{cur_key[2]}\t{cur_sum}')
