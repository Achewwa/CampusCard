from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, time, timedelta

from db import fetch_one, fetch_all, execute


def find_active_card_id(role: str, user_id: str) -> Optional[str]:
    role = (role or '').upper()

    if role == 'STUDENT':
        row = fetch_one(
            """
            SELECT c.card_id
            FROM student_card sc
            JOIN card c ON c.card_id = sc.card_id
            WHERE sc.student_id=%s AND c.status='ACTIVE'
            ORDER BY c.open_time DESC
            LIMIT 1
            """,
            (user_id,)
        )
        return row.get('card_id') if row else None

    if role == 'STAFF':
        row = fetch_one(
            """
            SELECT c.card_id
            FROM staff_card sc
            JOIN card c ON c.card_id = sc.card_id
            WHERE sc.staff_id=%s AND c.status='ACTIVE'
            ORDER BY c.open_time DESC
            LIMIT 1
            """,
            (user_id,)
        )
        return row.get('card_id') if row else None

    return None


def get_card_brief(card_id: str) -> Optional[Dict[str, Any]]:
    return fetch_one(
        "SELECT card_id, status, wallet_balance, subsidy_balance, open_time FROM card WHERE card_id=%s",
        (card_id,)
    )


def get_today_pay_sum(card_id: str) -> float:
    row = fetch_one(
        """
        SELECT COALESCE(SUM(amount), 0) AS s
        FROM txn
        WHERE card_id=%s
          AND txn_type='PAY'
          AND DATE(txn_time)=CURDATE()
        """,
        (card_id,)
    )
    return float(row.get('s') or 0)


def list_merchants_with_fee() -> List[Dict[str, Any]]:
    return fetch_all(
        """
        SELECT merchant_id, merchant_name, default_fee
        FROM merchant
        ORDER BY merchant_id ASC
        """,
        ()
    )


def insert_pay_by_merchant_default_fee(card_id: str, merchant_id: int) -> None:
    # 用商户表的 default_fee 作为扣费金额（固定）
    row = fetch_one(
        "SELECT default_fee FROM merchant WHERE merchant_id=%s",
        (merchant_id,)
    )
    if not row:
        raise ValueError('商户不存在')

    fee = row.get('default_fee')
    execute(
        """
        INSERT INTO txn(card_id, txn_time, txn_type, amount, merchant_id)
        VALUES(%s, NOW(), 'PAY', %s, %s)
        """,
        (card_id, fee, merchant_id)
    )


def insert_recharge(card_id: str, amount: float) -> None:
    execute(
        """
        INSERT INTO txn(card_id, txn_time, txn_type, amount, merchant_id)
        VALUES(%s, NOW(), 'RECHARGE', %s, NULL)
        """,
        (card_id, amount)
    )


def list_access_points() -> List[Dict[str, Any]]:
    return fetch_all(
        """
        SELECT ap.access_point_id, ap.point_name, b.building_name, u.unit_name AS manage_unit_name
        FROM access_point ap
        JOIN building b ON b.building_id = ap.building_id
        JOIN unit u ON u.unit_id = ap.unit_id
        ORDER BY ap.access_point_id ASC
        """,
        ()
    )


def get_person_profile(role: str, user_id: str) -> Optional[Dict[str, Any]]:
    role = (role or '').upper()

    if role == 'STUDENT':
        return fetch_one(
            "SELECT student_id AS user_id, name, gender, unit_id FROM student WHERE student_id=%s",
            (user_id,)
        )

    if role == 'STAFF':
        return fetch_one(
            "SELECT staff_id AS user_id, name, gender, unit_id FROM staff WHERE staff_id=%s",
            (user_id,)
        )

    return None


def _weekday_bitmask(dt: datetime) -> int:
    # schema: bit0=Mon ... bit6=Sun
    # python weekday(): Mon=0..Sun=6
    return 1 << dt.weekday()

def _to_seconds(x) -> int:
    """
    将 MySQL TIME 可能返回的类型统一成“秒数”：
      - datetime.time
      - datetime.timedelta（PyMySQL 常用）
      - str（兜底）
    """
    if x is None:
        return 0

    if isinstance(x, time):
        return x.hour * 3600 + x.minute * 60 + x.second

    if isinstance(x, timedelta):
        # TIME 可能超过 24h 吗？你规则一般不会，但这里兼容
        return int(x.total_seconds()) % (24 * 3600)

    if isinstance(x, str):
        # 'HH:MM:SS' 或 'HH:MM'
        parts = x.split(':')
        if len(parts) >= 2:
            h = int(parts[0] or 0)
            m = int(parts[1] or 0)
            s = int(parts[2] or 0) if len(parts) >= 3 else 0
            return (h * 3600 + m * 60 + s) % (24 * 3600)

    # 兜底：尽量转 str 再解析
    try:
        return _to_seconds(str(x))
    except Exception:
        return 0

def _time_in_window(now_t: time, start_x, end_x) -> bool:
    """
    now_t: datetime.time
    start_x/end_x: 可能是 datetime.time 或 datetime.timedelta
    支持跨日窗口：start > end 表示跨日（例如 22:00-06:00）
    """
    now_s = _to_seconds(now_t)
    start_s = _to_seconds(start_x)
    end_s = _to_seconds(end_x)

    if start_s <= end_s:
        return start_s <= now_s <= end_s

    # 跨日：now >= start 或 now <= end
    return (now_s >= start_s) or (now_s <= end_s)


def _dir_match(rule_dir: str, direction: str) -> bool:
    # rule_dir: IN/OUT/BOTH
    if rule_dir == 'BOTH':
        return True
    return rule_dir == direction


def evaluate_access_and_insert_event(
    card_id: str,
    access_point_id: int,
    direction: str,
    role: str,
    unit_id: int,
    gender: str,
    dt: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    返回：
      {
        'decision': 'ALLOW'/'DENY',
        'deny_reason_code': None or code,
        'rule_id': None or id,
        'message': '给前端弹窗用的中文解释'
      }
    并且一定写入 access_event（ALLOW/DENY 都写）。
    """
    dt = dt or datetime.now()
    direction = (direction or 'IN').upper()
    role = (role or '').upper()
    gender = (gender or '').upper()

    # 0) 卡状态
    c = fetch_one("SELECT status FROM card WHERE card_id=%s", (card_id,))
    if not c:
        # 卡不存在：按 CARD_STATUS_INVALID 处理（找不到全局规则时用 0/None）
        rule = fetch_one(
            "SELECT rule_id FROM access_rule WHERE rule_type='CARD_STATUS' AND enabled=1 LIMIT 1",
            ()
        )
        rule_id = rule.get('rule_id') if rule else None

        # 插入 DENY（schema 要求 deny 必须有 rule_id，这里尽量拿到全局规则）
        if not rule_id:
            # 如果你数据里还没插入 CARD_STATUS 规则，这里会插不进去（rule_id 为空）
            # 更推荐你初始化数据中保证存在该规则
            raise ValueError('未配置全局 CARD_STATUS 规则，无法记录拒绝事件')

        execute(
            """
            INSERT INTO access_event(card_id, access_point_id, event_time, direction, decision, deny_reason_code, rule_id)
            VALUES(%s, %s, NOW(), %s, 'DENY', 'CARD_STATUS_INVALID', %s)
            """,
            (card_id, access_point_id, direction, rule_id)
        )
        return {
            'decision': 'DENY',
            'deny_reason_code': 'CARD_STATUS_INVALID',
            'rule_id': rule_id,
            'message': '卡片不存在或状态异常，拒绝通行。'
        }

    if c.get('status') != 'ACTIVE':
        rule = fetch_one(
            "SELECT rule_id FROM access_rule WHERE rule_type='CARD_STATUS' AND enabled=1 LIMIT 1",
            ()
        )
        rule_id = rule.get('rule_id') if rule else None
        if not rule_id:
            raise ValueError('未配置全局 CARD_STATUS 规则，无法记录拒绝事件')

        execute(
            """
            INSERT INTO access_event(card_id, access_point_id, event_time, direction, decision, deny_reason_code, rule_id)
            VALUES(%s, %s, NOW(), %s, 'DENY', 'CARD_STATUS_INVALID', %s)
            """,
            (card_id, access_point_id, direction, rule_id)
        )
        return {
            'decision': 'DENY',
            'deny_reason_code': 'CARD_STATUS_INVALID',
            'rule_id': rule_id,
            'message': '卡片非 ACTIVE（挂失/冻结），拒绝通行。'
        }

    # 1) 黑名单（门禁点 + card）
    bl = fetch_one(
        """
        SELECT rule_id
        FROM access_rule
        WHERE enabled=1
          AND rule_type='BLACKLIST'
          AND access_point_id=%s
          AND card_id=%s
        LIMIT 1
        """,
        (access_point_id, card_id)
    )
    if bl:
        rule_id = bl.get('rule_id')
        execute(
            """
            INSERT INTO access_event(card_id, access_point_id, event_time, direction, decision, deny_reason_code, rule_id)
            VALUES(%s, %s, NOW(), %s, 'DENY', 'BLACKLISTED', %s)
            """,
            (card_id, access_point_id, direction, rule_id)
        )
        return {
            'decision': 'DENY',
            'deny_reason_code': 'BLACKLISTED',
            'rule_id': rule_id,
            'message': '该卡在该门禁点黑名单中，拒绝通行。'
        }

    # 2) TIME_WINDOW：先筛“维度匹配”的规则，再判断是否在时段/星期内
    # person_type: STUDENT/STAFF/ALL
    # unit_id: NULL 表示 ALL
    # gender: M/F/ALL
    # direction: IN/OUT/BOTH
    rules = fetch_all(
        """
        SELECT rule_id, start_time, end_time, days_mask, person_type, unit_id, gender, direction
        FROM access_rule
        WHERE enabled=1
          AND rule_type='TIME_WINDOW'
          AND access_point_id=%s
          AND (person_type='ALL' OR person_type=%s)
          AND (unit_id IS NULL OR unit_id=%s)
          AND (gender='ALL' OR gender=%s)
          AND (direction='BOTH' OR direction=%s)
        ORDER BY
          (person_type='ALL') ASC,
          (unit_id IS NULL) ASC,
          (gender='ALL') ASC,
          (direction='BOTH') ASC,
          rule_id ASC
        """,
        (access_point_id, role, unit_id, gender, direction)
    )

    now_t = dt.time()
    now_mask = _weekday_bitmask(dt)

    if rules:
        # 存在匹配维度的允许规则：只要有一条窗口包含当前时间即可 ALLOW，否则 OUT_OF_SCHEDULE
        for r in rules:
            start_t = r.get('start_time')
            end_t = r.get('end_time')
            days_mask = int(r.get('days_mask') or 0)

            if (days_mask & now_mask) == 0:
                continue
            if _time_in_window(now_t, start_t, end_t):
                # ALLOW
                execute(
                    """
                    INSERT INTO access_event(card_id, access_point_id, event_time, direction, decision, deny_reason_code, rule_id)
                    VALUES(%s, %s, NOW(), %s, 'ALLOW', NULL, NULL)
                    """,
                    (card_id, access_point_id, direction)
                )
                return {
                    'decision': 'ALLOW',
                    'deny_reason_code': None,
                    'rule_id': None,
                    'message': '允许通行。'
                }

        # 没有任何允许窗口命中：用“最相关”的那条 TIME_WINDOW 规则作为 rule_id，拒绝原因 OUT_OF_SCHEDULE
        rule_id = rules[0].get('rule_id')
        execute(
            """
            INSERT INTO access_event(card_id, access_point_id, event_time, direction, decision, deny_reason_code, rule_id)
            VALUES(%s, %s, NOW(), %s, 'DENY', 'OUT_OF_SCHEDULE', %s)
            """,
            (card_id, access_point_id, direction, rule_id)
        )
        return {
            'decision': 'DENY',
            'deny_reason_code': 'OUT_OF_SCHEDULE',
            'rule_id': rule_id,
            'message': '当前时间不在允许通行时段内，拒绝通行。'
        }

    # 3) 没有任何可用 TIME_WINDOW：找 DEFAULT_DENY，拒绝 NO_APPLICABLE_RULE
    dd = fetch_one(
        """
        SELECT rule_id
        FROM access_rule
        WHERE enabled=1
          AND rule_type='DEFAULT_DENY'
          AND access_point_id=%s
        LIMIT 1
        """,
        (access_point_id,)
    )
    if not dd:
        raise ValueError('未配置 DEFAULT_DENY 规则，无法记录拒绝事件')

    rule_id = dd.get('rule_id')
    execute(
        """
        INSERT INTO access_event(card_id, access_point_id, event_time, direction, decision, deny_reason_code, rule_id)
        VALUES(%s, %s, NOW(), %s, 'DENY', 'NO_APPLICABLE_RULE', %s)
        """,
        (card_id, access_point_id, direction, rule_id)
    )
    return {
        'decision': 'DENY',
        'deny_reason_code': 'NO_APPLICABLE_RULE',
        'rule_id': rule_id,
        'message': '该门禁点未配置适用的允许规则，拒绝通行。'
    }
