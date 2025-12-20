# scripts/generate_operation_log.py
import random
from datetime import datetime, timedelta
from pathlib import Path

from db import get_conn


# ----------------------------
# Time window (match your dataset)
# ----------------------------
START_DT = datetime(2025, 12, 14, 0, 0, 0)
END_DT = datetime(2025, 12, 28, 23, 59, 59)

OUT_PATH = Path('MapReduce/user_operation_log.txt')

RANDOM_SEED = 20251220
random.seed(RANDOM_SEED)

# App-side simulated ops (do NOT need 1-1 DB correspondence)
APP_OPS_PERSONAL = ['query-funds', 'view-txn', 'view-access-log']
APP_OP_UPDATE_PROFILE = 'update-profile'
APP_OP_DEPT_QUERY = 'dept-stats-query'
APP_OP_DEPT_EXPORT = 'dept-stats-export'


def _fmt_line(dt: datetime, username: str, op: str) -> str:
    return f'{dt.strftime("%Y/%m/%d")}\t{dt.strftime("%H:%M:%S")}\t{username}\t{op}\n'


def _clamp_dt(dt: datetime) -> datetime:
    if dt < START_DT:
        return START_DT
    if dt > END_DT:
        return END_DT
    return dt


def _rand_dt_between(a: datetime, b: datetime) -> datetime:
    delta = int((b - a).total_seconds())
    sec = random.randint(0, max(delta, 0))
    return a + timedelta(seconds=sec)


def _dedup_same_second(events: list[tuple[datetime, str, str]]) -> list[tuple[datetime, str, str]]:
    """
    Avoid multiple operations for the same user at the same second.
    """
    events.sort(key=lambda x: (x[1], x[0], x[2]))
    seen = set()
    out: list[tuple[datetime, str, str]] = []
    for dt, u, op in events:
        key = (u, dt.strftime('%Y-%m-%d %H:%M:%S'))
        if key in seen:
            continue
        seen.add(key)
        out.append((dt, u, op))
    return out


def _fetch_card_owner_maps(conn) -> tuple[dict[str, str], dict[str, str]]:
    """
    Returns:
      card_to_username: card_id -> (student_id or staff_id)
      username_to_role: username -> 'student' or 'staff'
    """
    sql = '''
    SELECT sc.card_id AS card_id, sc.student_id AS username, 'student' AS role
    FROM student_card sc
    UNION ALL
    SELECT tc.card_id AS card_id, tc.staff_id AS username, 'staff' AS role
    FROM staff_card tc
    '''
    cur = conn.cursor(dictionary=True)
    cur.execute(sql)
    rows = cur.fetchall()
    cur.close()

    card_to_username: dict[str, str] = {}
    username_to_role: dict[str, str] = {}

    for r in rows:
        card_id = r['card_id']
        username = r['username']
        role = r['role']
        card_to_username[card_id] = username
        username_to_role[username] = role

    return card_to_username, username_to_role


def _fetch_real_events(conn, card_to_username: dict[str, str]) -> list[tuple[datetime, str, str]]:
    """
    Real events must correspond 1-1 with DB rows:
      pay/recharge from txn
      access-in/access-out from access_event (SUCCESS only)
    """
    events: list[tuple[datetime, str, str]] = []

    # txn -> pay/recharge
    sql_txn = '''
    SELECT txn_time AS op_time, txn_type AS txn_type, card_id AS card_id
    FROM txn
    WHERE txn_time >= %s AND txn_time <= %s
    '''
    cur = conn.cursor(dictionary=True)
    cur.execute(sql_txn, (START_DT, END_DT))
    for row in cur.fetchall():
        username = card_to_username.get(row['card_id'])
        if not username:
            # If txn exists for an unbound card_id, we cannot output student/staff_id as required -> skip.
            continue

        if row['txn_type'] == 'PAY':
            op = 'pay'
        elif row['txn_type'] == 'RECHARGE':
            op = 'recharge'
        else:
            # schema enum protects this; keep a safe guard
            continue

        events.append((row['op_time'], username, op))
    cur.close()

    # access_event (SUCCESS only) -> access-in/access-out
    sql_access = '''
    SELECT event_time AS op_time, direction AS direction, card_id AS card_id
    FROM access_event
    WHERE event_time >= %s AND event_time <= %s
      AND decision = 'ALLOW'
    '''
    cur = conn.cursor(dictionary=True)
    cur.execute(sql_access, (START_DT, END_DT))
    for row in cur.fetchall():
        username = card_to_username.get(row['card_id'])
        if not username:
            continue

        direction = (row.get('direction') or '').upper()
        if direction == 'IN':
            op = 'access-in'
        elif direction == 'OUT':
            op = 'access-out'
        else:
            continue

        events.append((row['op_time'], username, op))
    cur.close()

    return events


def _generate_app_ops_for_user(username: str, role: str, base_times: list[datetime]) -> list[tuple[datetime, str, str]]:
    """
    Simulate app-side operations (not 1-1 with DB).
    Strategy:
      - Around real events, users may check funds / view txn / view access logs
      - Occasionally update profile
      - Staff occasionally runs dept stats query/export
    """
    out: list[tuple[datetime, str, str]] = []

    # 1) Around each real event, generate 0~2 app ops
    for t in base_times:
        # after event within 5~180s: query funds / view txn / view access log
        if random.random() < 0.50:
            dt = _clamp_dt(t + timedelta(seconds=random.randint(5, 180)))
            out.append((dt, username, random.choice(APP_OPS_PERSONAL)))

        # later within 10~180 minutes: view txn is common
        if random.random() < 0.20:
            dt = _clamp_dt(t + timedelta(minutes=random.randint(10, 180)))
            out.append((dt, username, 'view-txn'))

    # 2) update profile low frequency (within the window)
    if random.random() < 0.10:
        dt = _rand_dt_between(START_DT + timedelta(hours=9), END_DT - timedelta(hours=1))
        out.append((dt, username, APP_OP_UPDATE_PROFILE))

    # 3) dept stats ops for staff only
    if role == 'staff':
        for _ in range(random.randint(0, 3)):
            dt = _rand_dt_between(START_DT + timedelta(hours=9), END_DT - timedelta(hours=1))
            out.append((dt, username, APP_OP_DEPT_QUERY))
        for _ in range(random.randint(0, 2)):
            dt = _rand_dt_between(START_DT + timedelta(hours=10), END_DT - timedelta(hours=1))
            out.append((dt, username, APP_OP_DEPT_EXPORT))

    return out


def main() -> None:
    conn = get_conn()

    # mapping: card_id -> student_id/staff_id, and username -> role
    card_to_username, username_to_role = _fetch_card_owner_maps(conn)

    # real events from DB
    real_events = _fetch_real_events(conn, card_to_username)

    # group base timestamps per user
    base_by_user: dict[str, list[datetime]] = {}
    for dt, u, _ in real_events:
        base_by_user.setdefault(u, []).append(dt)

    # simulated app-side events
    app_events: list[tuple[datetime, str, str]] = []
    for u, base_times in base_by_user.items():
        role = username_to_role.get(u, 'student')
        app_events.extend(_generate_app_ops_for_user(u, role, base_times))

    # merge, clamp, dedup, sort
    all_events = real_events + app_events
    all_events = [(_clamp_dt(dt), u, op) for (dt, u, op) in all_events]
    all_events = _dedup_same_second(all_events)
    all_events.sort(key=lambda x: (x[0], x[1], x[2]))

    # write file
    with OUT_PATH.open('w', encoding='utf-8') as f:
        for dt, u, op in all_events:
            f.write(_fmt_line(dt, u, op))

    conn.close()
    print(f'Wrote {len(all_events)} lines to {OUT_PATH.as_posix()}')


if __name__ == '__main__':
    main()
