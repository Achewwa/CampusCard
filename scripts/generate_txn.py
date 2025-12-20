# scripts/generate_txn.py
import random
from datetime import datetime, timedelta

from db import get_conn, execute, commit, rollback

# ========= 配置区 =========
SEED = 20251219
MIN_TXN_PER_CARD = 6          # 每张卡至少生成多少条流水（建议 >= 5）
MAX_TXN_PER_CARD = 12

# 交易时间范围（闭区间）
START_DATE = datetime(2025, 12, 14, 0, 0, 0)
END_DATE = datetime(2025, 12, 28, 23, 59, 59)

# 消费金额范围
PAY_MIN = 2.0
PAY_MAX = 35.0

# 充值金额范围
RECHARGE_MIN = 50.0
RECHARGE_MAX = 300.0

# 充值概率（余额足够时）
BASE_RECHARGE_PROB = 0.12

# 余额低于该阈值时，强制优先充值（避免触发器拒绝）
LOW_BALANCE_THRESHOLD = 30.0

# 每插入多少条提交一次（避免单事务太大）
COMMIT_EVERY = 200
# ==========================


def random_datetime(start_dt: datetime, end_dt: datetime) -> datetime:
    """Uniform random datetime between start_dt and end_dt."""
    delta = end_dt - start_dt
    seconds = int(delta.total_seconds())
    offset = random.randint(0, seconds)
    return start_dt + timedelta(seconds=offset)


def rand_amount(a_min: float, a_max: float) -> float:
    # 两位小数
    return round(random.uniform(a_min, a_max), 2)


def fetch_cards(conn):
    """
    拉取可用于生成交易的卡：
    """
    cur = execute(conn, """
        SELECT card_id, status, wallet_balance
        FROM card
        WHERE status='ACTIVE'
    """)
    return cur.fetchall()


def fetch_merchants(conn):
    cur = execute(conn, """
        SELECT merchant_id
        FROM merchant
        ORDER BY merchant_id
    """)
    return [row[0] for row in cur.fetchall()]


def insert_recharge(conn, card_id: str, txn_time: datetime, amount: float):
    execute(conn, """
        INSERT INTO txn (card_id, txn_time, txn_type, amount, merchant_id)
        VALUES (%s, %s, 'RECHARGE', %s, NULL)
    """, (card_id, txn_time, amount))


def insert_pay(conn, card_id: str, txn_time: datetime, amount: float, merchant_id: int):
    execute(conn, """
        INSERT INTO txn (card_id, txn_time, txn_type, amount, merchant_id)
        VALUES (%s, %s, 'PAY', %s, %s)
    """, (card_id, txn_time, amount, merchant_id))


def main():
    random.seed(SEED)

    conn = get_conn()
    inserted = 0
    skipped = 0

    try:
        merchants = fetch_merchants(conn)
        if not merchants:
            raise RuntimeError('No merchants found. Please run init_data.sql first.')

        cards = fetch_cards(conn)
        if not cards:
            raise RuntimeError('No cards found. Please generate users/cards first.')

        # 为了尽量避免触发器拒绝：我们用本地余额做规划
        # 触发器会更新真实余额；只要我们本地不透支，基本不会失败
        for (card_id, status, wallet_balance) in cards:
            if status != 'ACTIVE':
                continue

            local_balance = float(wallet_balance)
            n_txn = random.randint(MIN_TXN_PER_CARD, MAX_TXN_PER_CARD)

            for _ in range(n_txn):
                txn_time = random_datetime(START_DATE, END_DATE)

                # 余额过低时，优先充值，避免 PAY 被拒绝
                if local_balance < LOW_BALANCE_THRESHOLD:
                    amt = rand_amount(RECHARGE_MIN, RECHARGE_MAX)
                    try:
                        insert_recharge(conn, card_id, txn_time, amt)
                        local_balance += amt
                        inserted += 1
                    except Exception:
                        # 理论上很少失败（除非卡状态触发器拒绝充值）
                        skipped += 1
                    continue

                # 正常情况下按概率选择充值或消费
                do_recharge = random.random() < BASE_RECHARGE_PROB
                if do_recharge:
                    amt = rand_amount(RECHARGE_MIN, RECHARGE_MAX)
                    try:
                        insert_recharge(conn, card_id, txn_time, amt)
                        local_balance += amt
                        inserted += 1
                    except Exception:
                        skipped += 1
                else:
                    merchant_id = random.choice(merchants)

                    # 消费金额不能超过余额；留一点余量更稳
                    max_pay = min(PAY_MAX, max(0.0, local_balance))
                    if max_pay < PAY_MIN:
                        # 余额不足以进行最小消费，改为充值
                        amt = rand_amount(RECHARGE_MIN, RECHARGE_MAX)
                        try:
                            insert_recharge(conn, card_id, txn_time, amt)
                            local_balance += amt
                            inserted += 1
                        except Exception:
                            skipped += 1
                    else:
                        amt = rand_amount(PAY_MIN, max_pay)
                        try:
                            insert_pay(conn, card_id, txn_time, amt, merchant_id)
                            local_balance -= amt
                            inserted += 1
                        except Exception:
                            # 触发器可能因并发/状态导致拒绝；失败就跳过
                            skipped += 1

                if inserted > 0 and inserted % COMMIT_EVERY == 0:
                    commit(conn)

        commit(conn)
        print(f'generate_txn done. inserted={inserted}, skipped={skipped}')

    except Exception as e:
        rollback(conn)
        print('error occurred, rollback.')
        raise e

    finally:
        conn.close()


if __name__ == '__main__':
    main()
