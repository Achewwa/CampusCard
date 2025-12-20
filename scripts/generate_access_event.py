# scripts/generate_access_event.py
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, time
from typing import Dict, List, Optional, Tuple

from db import get_conn, execute, commit, rollback

def to_time(x):
    '''
    Normalize DB TIME types to datetime.time.
    mysqlclient / pymysql may return TIME as datetime.timedelta.
    '''
    if x is None:
        return None
    if isinstance(x, time):
        return x
    # mysqlclient sometimes returns TIME as timedelta
    if isinstance(x, timedelta):
        total = int(x.total_seconds())
        total %= 24 * 3600
        h = total // 3600
        m = (total % 3600) // 60
        s = total % 60
        return time(h, m, s)
    # fallback: string 'HH:MM:SS'
    if isinstance(x, str):
        parts = x.split(':')
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        s = int(parts[2]) if len(parts) > 2 else 0
        return time(h, m, s)
    raise TypeError(f'Unsupported TIME type: {type(x)} value={x}')


# ========= 配置区 =========
SEED = 20251219

MIN_EVENT_PER_CARD = 10
MAX_EVENT_PER_CARD = 24

START_DATE = datetime(2025, 12, 14, 0, 0, 0)
END_DATE = datetime(2025, 12, 28, 23, 59, 59)

# 成功通行比例更高：默认约 97% ALLOW
DENY_PROB = 0.03

# DENY 类别比例（总和 = 1.0）
DENY_KIND_PROB = [
    ('CARD_STATUS_INVALID', 0),
    ('BLACKLISTED', 0),
    ('NO_APPLICABLE_RULE', 0.4),
    ('OUT_OF_SCHEDULE', 0.6),
]

DIRECTION_PROB = [('IN', 0.52), ('OUT', 0.48)]

COMMIT_EVERY = 300
# ==========================


@dataclass(frozen=True)
class CardInfo:
    card_id: str
    status: str                 # 'ACTIVE'/'LOST'/'FROZEN'
    person_type: str            # 'STUDENT'/'STAFF'
    unit_id: int
    gender: str                 # 'M'/'F'


@dataclass(frozen=True)
class TimeWindowRule:
    rule_id: int
    access_point_id: int
    person_type: str            # 'STUDENT'/'STAFF'/'ALL'
    unit_id: Optional[int]      # NULL => ALL
    gender: str                 # 'M'/'F'/'ALL'
    direction: str              # 'IN'/'OUT'/'BOTH'
    start_time: time
    end_time: time
    days_mask: int              # 1..127


def weighted_choice(weighted_items):
    r = random.random()
    s = 0.0
    for val, w in weighted_items:
        s += w
        if r <= s:
            return val
    return weighted_items[-1][0]


def random_datetime(start_dt: datetime, end_dt: datetime) -> datetime:
    delta = end_dt - start_dt
    seconds = int(delta.total_seconds())
    offset = random.randint(0, seconds)
    return start_dt + timedelta(seconds=offset)


def dt_in_window(dt: datetime, rule: TimeWindowRule) -> bool:
    dow = dt.weekday()  # Mon=0..Sun=6
    if not ((rule.days_mask >> dow) & 1):
        return False

    t = dt.time()
    s = rule.start_time
    e = rule.end_time

    if s < e:
        return s <= t <= e

    if s > e:
        return (t >= s) or (t <= e)

    # s == e: treat as empty window
    return False


def matches_rule_dims(card: CardInfo, direction: str, rule: TimeWindowRule) -> bool:
    if rule.person_type != 'ALL' and rule.person_type != card.person_type:
        return False

    if rule.unit_id is not None and rule.unit_id != card.unit_id:
        return False

    if rule.gender != 'ALL' and rule.gender != card.gender:
        return False

    if rule.direction != 'BOTH' and rule.direction != direction:
        return False

    return True


def more_specific(a: TimeWindowRule, b: TimeWindowRule) -> bool:
    def score(r: TimeWindowRule) -> Tuple[int, int, int, int]:
        return (
            1 if r.unit_id is not None else 0,
            1 if r.person_type != 'ALL' else 0,
            1 if r.gender != 'ALL' else 0,
            1 if r.direction != 'BOTH' else 0,
        )

    sa = score(a)
    sb = score(b)
    if sa != sb:
        return sa > sb
    return a.rule_id < b.rule_id


def pick_most_specific(rules: List[TimeWindowRule]) -> TimeWindowRule:
    best = rules[0]
    for r in rules[1:]:
        if more_specific(r, best):
            best = r
    return best


def fetch_cards_with_owner(conn) -> List[CardInfo]:
    """
    Join card to either student or staff via student_card/staff_card.
    Assumption (your schema):
      - card(card_id, status)
      - student_card(student_id, card_id) -> student(student_id, gender, unit_id)
      - staff_card(staff_id, card_id)     -> staff(staff_id, gender, unit_id)
    """
    cur = execute(conn, """
        SELECT
            c.card_id,
            c.status,
            'STUDENT' AS person_type,
            s.unit_id,
            s.gender
        FROM card c
        JOIN student_card sc ON sc.card_id = c.card_id
        JOIN student s ON s.student_id = sc.student_id

        UNION ALL

        SELECT
            c.card_id,
            c.status,
            'STAFF' AS person_type,
            t.unit_id,
            t.gender
        FROM card c
        JOIN staff_card tc ON tc.card_id = c.card_id
        JOIN staff t ON t.staff_id = tc.staff_id
    """)
    rows = cur.fetchall()

    cards: List[CardInfo] = []
    for (card_id, status, person_type, unit_id, gender) in rows:
        cards.append(CardInfo(
            card_id=str(card_id),
            status=str(status),
            person_type=str(person_type),
            unit_id=int(unit_id),
            gender=str(gender),
        ))
    return cards


def fetch_access_points(conn) -> List[int]:
    cur = execute(conn, """
        SELECT access_point_id
        FROM access_point
        ORDER BY access_point_id
    """)
    return [int(r[0]) for r in cur.fetchall()]


def fetch_rule_anchors(conn) -> Tuple[int, Dict[int, int]]:
    # global CARD_STATUS anchor
    cur = execute(conn, """
        SELECT rule_id
        FROM access_rule
        WHERE rule_type='CARD_STATUS' AND enabled=1
        ORDER BY rule_id
        LIMIT 1
    """)
    row = cur.fetchone()
    if not row:
        raise RuntimeError('No CARD_STATUS rule found in access_rule. Please init rules first.')
    card_status_rule_id = int(row[0])

    # DEFAULT_DENY per access_point
    cur = execute(conn, """
        SELECT access_point_id, rule_id
        FROM access_rule
        WHERE rule_type='DEFAULT_DENY' AND enabled=1 AND access_point_id IS NOT NULL
    """)
    default_deny: Dict[int, int] = {}
    for ap_id, rule_id in cur.fetchall():
        default_deny[int(ap_id)] = int(rule_id)

    if not default_deny:
        raise RuntimeError('No DEFAULT_DENY rules found. Please init rules first.')

    return card_status_rule_id, default_deny


def fetch_time_window_rules(conn) -> Dict[int, List[TimeWindowRule]]:
    cur = execute(conn, """
        SELECT
            rule_id,
            access_point_id,
            person_type,
            unit_id,
            gender,
            direction,
            start_time,
            end_time,
            days_mask
        FROM access_rule
        WHERE rule_type='TIME_WINDOW' AND enabled=1
    """)
    by_point: Dict[int, List[TimeWindowRule]] = {}
    for row in cur.fetchall():
        rule = TimeWindowRule(
            rule_id=int(row[0]),
            access_point_id=int(row[1]),
            person_type=str(row[2]),
            unit_id=row[3] if row[3] is not None else None,
            gender=str(row[4]),
            direction=str(row[5]),
            start_time=to_time(row[6]),
            end_time=to_time(row[7]),
            days_mask=int(row[8]),
        )
        by_point.setdefault(rule.access_point_id, []).append(rule)
    return by_point


def blacklist_rule_lookup(conn, card_id: str, access_point_id: int) -> Optional[int]:
    cur = execute(conn, """
        SELECT rule_id
        FROM access_rule
        WHERE rule_type='BLACKLIST'
          AND enabled=1
          AND access_point_id=%s
          AND card_id=%s
        ORDER BY rule_id
        LIMIT 1
    """, (access_point_id, card_id))
    row = cur.fetchone()
    return int(row[0]) if row else None


def insert_event_allow(conn, card_id: str, access_point_id: int, event_time: datetime, direction: str):
    execute(conn, """
        INSERT INTO access_event (
            card_id, access_point_id, event_time, direction,
            decision, deny_reason_code, rule_id
        )
        VALUES (%s, %s, %s, %s, 'ALLOW', NULL, NULL)
    """, (card_id, access_point_id, event_time, direction))


def insert_event_deny(conn, card_id: str, access_point_id: int, event_time: datetime, direction: str,
                      deny_reason_code: str, rule_id: int):
    execute(conn, """
        INSERT INTO access_event (
            card_id, access_point_id, event_time, direction,
            decision, deny_reason_code, rule_id
        )
        VALUES (%s, %s, %s, %s, 'DENY', %s, %s)
    """, (card_id, access_point_id, event_time, direction, deny_reason_code, rule_id))


def find_rules_for_request(
    card: CardInfo,
    access_point_id: int,
    direction: str,
    dt: datetime,
    rules_by_point: Dict[int, List[TimeWindowRule]],
) -> Tuple[List[TimeWindowRule], List[TimeWindowRule]]:
    rules = rules_by_point.get(access_point_id, [])
    matched = [r for r in rules if matches_rule_dims(card, direction, r)]
    allowing = [r for r in matched if dt_in_window(dt, r)]
    return matched, allowing


def random_dt_inside_rule_window(rule: TimeWindowRule, start_dt: datetime, end_dt: datetime) -> datetime:
    for _ in range(200):
        dt = random_datetime(start_dt, end_dt)
        if dt_in_window(dt, rule):
            return dt
    return random_datetime(start_dt, end_dt)


def random_dt_outside_all(matched_rules: List[TimeWindowRule], start_dt: datetime, end_dt: datetime) -> datetime:
    for _ in range(400):
        dt = random_datetime(start_dt, end_dt)
        if all(not dt_in_window(dt, r) for r in matched_rules):
            return dt
    return random_datetime(start_dt, end_dt)


def choose_card_for_status_denial(cards: List[CardInfo]) -> CardInfo:
    non_active = [c for c in cards if c.status != 'ACTIVE']
    if non_active:
        return random.choice(non_active)
    return random.choice(cards)


def main():
    random.seed(SEED)

    conn = get_conn()
    inserted = 0
    skipped = 0

    try:
        points = fetch_access_points(conn)
        if not points:
            raise RuntimeError('No access points found. Please run init_data.sql first.')

        cards = fetch_cards_with_owner(conn)
        if not cards:
            raise RuntimeError('No cards bound to student/staff found. Please generate bindings first.')

        card_status_rule_id, default_deny_by_point = fetch_rule_anchors(conn)
        time_rules_by_point = fetch_time_window_rules(conn)

        for card in cards:
            n_events = random.randint(MIN_EVENT_PER_CARD, MAX_EVENT_PER_CARD)

            for _ in range(n_events):
                access_point_id = random.choice(points)
                direction = weighted_choice(DIRECTION_PROB)

                try:
                    if random.random() < DENY_PROB:
                        deny_kind = weighted_choice(DENY_KIND_PROB)

                        if deny_kind == 'CARD_STATUS_INVALID':
                            c2 = choose_card_for_status_denial(cards)
                            event_time = random_datetime(START_DATE, END_DATE)
                            insert_event_deny(
                                conn, c2.card_id, access_point_id, event_time, direction,
                                'CARD_STATUS_INVALID', card_status_rule_id
                            )

                        elif deny_kind == 'BLACKLISTED':
                            event_time = random_datetime(START_DATE, END_DATE)
                            bl_rule_id = blacklist_rule_lookup(conn, card.card_id, access_point_id)
                            if bl_rule_id is None:
                                # fallback to time-based deny with correct semantics
                                matched, _ = find_rules_for_request(card, access_point_id, direction, event_time, time_rules_by_point)
                                if not matched:
                                    rule_id = default_deny_by_point[access_point_id]
                                    insert_event_deny(conn, card.card_id, access_point_id, event_time, direction, 'NO_APPLICABLE_RULE', rule_id)
                                else:
                                    rule_for_explain = pick_most_specific(matched)
                                    event_time = random_dt_outside_all(matched, START_DATE, END_DATE)
                                    insert_event_deny(conn, card.card_id, access_point_id, event_time, direction, 'OUT_OF_SCHEDULE', rule_for_explain.rule_id)
                            else:
                                insert_event_deny(conn, card.card_id, access_point_id, event_time, direction, 'BLACKLISTED', bl_rule_id)

                        elif deny_kind == 'NO_APPLICABLE_RULE':
                            event_time = random_datetime(START_DATE, END_DATE)
                            matched, _ = find_rules_for_request(card, access_point_id, direction, event_time, time_rules_by_point)
                            if matched:
                                # If matched exists, this is not NO_APPLICABLE_RULE; switch to OUT_OF_SCHEDULE
                                rule_for_explain = pick_most_specific(matched)
                                event_time = random_dt_outside_all(matched, START_DATE, END_DATE)
                                insert_event_deny(conn, card.card_id, access_point_id, event_time, direction, 'OUT_OF_SCHEDULE', rule_for_explain.rule_id)
                            else:
                                rule_id = default_deny_by_point[access_point_id]
                                insert_event_deny(conn, card.card_id, access_point_id, event_time, direction, 'NO_APPLICABLE_RULE', rule_id)

                        else:
                            # OUT_OF_SCHEDULE: must have matched rules but event_time outside all windows
                            found = False
                            for _try in range(30):
                                ap = random.choice(points)
                                dir2 = weighted_choice(DIRECTION_PROB)
                                dt0 = random_datetime(START_DATE, END_DATE)
                                matched, _ = find_rules_for_request(card, ap, dir2, dt0, time_rules_by_point)
                                if matched:
                                    dt_denied = random_dt_outside_all(matched, START_DATE, END_DATE)
                                    rule_for_explain = pick_most_specific(matched)
                                    insert_event_deny(conn, card.card_id, ap, dt_denied, dir2, 'OUT_OF_SCHEDULE', rule_for_explain.rule_id)
                                    found = True
                                    break

                            if not found:
                                event_time = random_datetime(START_DATE, END_DATE)
                                rule_id = default_deny_by_point[access_point_id]
                                insert_event_deny(conn, card.card_id, access_point_id, event_time, direction, 'NO_APPLICABLE_RULE', rule_id)

                    else:
                        # ALLOW: prefer generating inside an allowed window
                        event_time = random_datetime(START_DATE, END_DATE)
                        matched, allowing = find_rules_for_request(card, access_point_id, direction, event_time, time_rules_by_point)

                        if allowing:
                            chosen = random.choice(allowing)
                            event_time = random_dt_inside_rule_window(chosen, START_DATE, END_DATE)
                            insert_event_allow(conn, card.card_id, access_point_id, event_time, direction)
                        else:
                            # Try to find any allowed scenario for this card (keeps ALLOW rate high)
                            success = False
                            for _try in range(25):
                                ap = random.choice(points)
                                dir2 = weighted_choice(DIRECTION_PROB)
                                dt0 = random_datetime(START_DATE, END_DATE)
                                _, allowing2 = find_rules_for_request(card, ap, dir2, dt0, time_rules_by_point)
                                if allowing2:
                                    chosen = random.choice(allowing2)
                                    dt_ok = random_dt_inside_rule_window(chosen, START_DATE, END_DATE)
                                    insert_event_allow(conn, card.card_id, ap, dt_ok, dir2)
                                    success = True
                                    break

                            if not success:
                                # final fallback: allow anyway
                                insert_event_allow(conn, card.card_id, access_point_id, event_time, direction)

                    inserted += 1

                except Exception as e:
                    skipped += 1
                    if skipped <= 5:
                        print('insert failed:', e)
                        print('  card_id=', card.card_id, 'ap=', access_point_id, 'dir=', direction)

                if inserted > 0 and inserted % COMMIT_EVERY == 0:
                    commit(conn)

        commit(conn)
        print(f'generate_access_event done. inserted={inserted}, skipped={skipped}')

    except Exception as e:
        rollback(conn)
        print('error occurred, rollback.')
        raise e

    finally:
        conn.close()


if __name__ == '__main__':
    main()
