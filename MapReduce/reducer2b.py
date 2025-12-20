import sys

total = {}
ops = {}
all_actions = set()

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue

    parts = line.split('\t')
    if len(parts) != 4:
        continue

    kind, user, action, cnt = parts
    cnt = int(cnt)

    if kind == 'UTOTAL':
        total[user] = total.get(user, 0) + cnt
    elif kind == 'UOP':
        all_actions.add(action)
        if user not in ops:
            ops[user] = {}
        # reducer2a 已经聚合过，理论上这里每个 (user, action) 只出现一次；但仍做兜底累加
        ops[user][action] = ops[user].get(action, 0) + cnt

# Top 10 users by total ops (desc), then by user id (asc) for stable ties
top10 = sorted(total.items(), key=lambda x: (-x[1], x[0]))[:10]

actions = sorted(all_actions)

print('user\ttotal\t' + '\t'.join(actions))
for user, tot in top10:
    row = [user, str(tot)]
    user_ops = ops.get(user, {})
    for a in actions:
        row.append(str(user_ops.get(a, 0)))
    print('\t'.join(row))
