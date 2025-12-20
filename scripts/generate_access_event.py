# scripts/generate_access_event.py
import random
from datetime import datetime, timedelta

from db import get_conn, execute, commit, rollback

# ========= 配置区 =========
SEED = 20251219

MIN_EVENT_PER_CARD = 5        # 每张卡至少 5 条门禁记录
MAX_EVENT_PER_CARD = 12

START_DATE = datetime(2025, 12, 14, 0, 0, 0)
END_DATE = datetime(2025, 12, 28, 23, 59, 59)

# 少量拒绝记录比例（用于展示 deny_reason）
DENIED_PROB = 0.06

# 拒绝原因分布（可调整）
DENY_REASONS = [
    ('TIME', 0.35),
    ('UNIT', 0.25),
    ('GENDER', 0.20),
    ('NO_GRANT', 0.15),
    ('OTHER', 0.05),
]

# 进出方向分布（宿舍更可能 IN/OUT 成对，这里先简单随机）
DIRECTION_PROB = [('IN', 0.52), ('OUT', 0.48)]

COMMIT_EVERY = 300
# ==========================


def random_datetime(start_dt: datetime, end_dt: datetime) -> datetime:
    delta = end_dt - start_dt
    seconds = int(delta.total_seconds())
    offset = random.randint(0, seconds)
    return start_dt + timedelta(seconds=offset)


def weighted_choice(weighted_items):
    """weighted_items: list[(value, weight)]"""
    r = random.random()
    s = 0.0
    for val, w in weighted_items:
        s += w
        if r <= s:
            return val
    return weighted_items[-1][0]


def fetch_cards(conn):
    # 如果你希望只给 ACTIVE 卡生成门禁记录，可加 WHERE status='ACTIVE'
    cur = execute(conn, """
        SELECT card_id, status
        FROM card
    """)
    return cur.fetchall()


def fetch_access_points(conn):
    cur = execute(conn, """
        SELECT access_point_id
        FROM access_point
        ORDER BY access_point_id
    """)
    return [row[0] for row in cur.fetchall()]


def insert_event_success(conn, card_id: str, access_point_id: int, event_time: datetime, direction: str):
    execute(conn, """
        INSERT INTO access_event (
            card_id, access_point_id, event_time, direction, result, deny_reason
        )
        VALUES (%s, %s, %s, %s, 'SUCCESS', NULL)
    """, (card_id, access_point_id, event_time, direction))


def insert_event_denied(conn, card_id: str, access_point_id: int, event_time: datetime, direction: str, deny_reason: str):
    execute(conn, """
        INSERT INTO access_event (
            card_id, access_point_id, event_time, direction, result, deny_reason
        )
        VALUES (%s, %s, %s, %s, 'DENIED', %s)
    """, (card_id, access_point_id, event_time, direction, deny_reason))


def main():
    random.seed(SEED)

    conn = get_conn()
    inserted = 0
    skipped = 0

    try:
        points = fetch_access_points(conn)
        if not points:
            raise RuntimeError('No access points found. Please run init_data.sql first.')

        cards = fetch_cards(conn)
        if not cards:
            raise RuntimeError('No cards found. Please generate users/cards first.')

        for (card_id, status) in cards:
            # 如果你希望“非 ACTIVE 卡不产生门禁记录”，可取消注释
            # if status != 'ACTIVE':
            #     continue

            n_events = random.randint(MIN_EVENT_PER_CARD, MAX_EVENT_PER_CARD)

            for _ in range(n_events):
                event_time = random_datetime(START_DATE, END_DATE)
                access_point_id = random.choice(points)
                direction = weighted_choice(DIRECTION_PROB)

                try:
                    if random.random() < DENIED_PROB:
                        deny_reason = weighted_choice(DENY_REASONS)
                        insert_event_denied(conn, card_id, access_point_id, event_time, direction, deny_reason)
                    else:
                        insert_event_success(conn, card_id, access_point_id, event_time, direction)
                    inserted += 1
                except Exception:
                    skipped += 1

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
