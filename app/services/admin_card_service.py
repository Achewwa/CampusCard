from typing import Any, Dict, List, Optional, Tuple

from db import fetch_one, fetch_all, execute


def get_card_by_id(card_id: str) -> Optional[Dict[str, Any]]:
    return fetch_one(
        'SELECT card_id, status, open_time, wallet_balance, subsidy_balance '
        'FROM card WHERE card_id=%s',
        (card_id,)
    )


def create_card(card_id: str, status: str = 'FROZEN') -> int:
    # 显式写 status，避免默认 ACTIVE
    return execute(
        'INSERT INTO card (card_id, status) VALUES (%s, %s)',
        (card_id, status)
    )


def update_card_status(card_id: str, status: str) -> int:
    return execute(
        'UPDATE card SET status=%s WHERE card_id=%s',
        (status, card_id)
    )


def is_card_bound(card_id: str) -> bool:
    row = fetch_one(
        'SELECT 1 AS x FROM student_card WHERE card_id=%s LIMIT 1',
        (card_id,)
    )
    if row:
        return True
    row2 = fetch_one(
        'SELECT 1 AS x FROM staff_card WHERE card_id=%s LIMIT 1',
        (card_id,)
    )
    return bool(row2)


def bind_card_to_student(card_id: str, student_id: str) -> int:
    return execute(
        'INSERT INTO student_card (student_id, card_id) VALUES (%s, %s)',
        (student_id, card_id)
    )


def bind_card_to_staff(card_id: str, staff_id: str) -> int:
    return execute(
        'INSERT INTO staff_card (staff_id, card_id) VALUES (%s, %s)',
        (staff_id, card_id)
    )


def student_exists(student_id: str) -> bool:
    row = fetch_one('SELECT 1 AS x FROM student WHERE student_id=%s', (student_id,))
    return bool(row)


def staff_exists(staff_id: str) -> bool:
    row = fetch_one('SELECT 1 AS x FROM staff WHERE staff_id=%s', (staff_id,))
    return bool(row)


def find_active_card_for_user(role: str, user_id: str) -> Optional[str]:
    if role == 'STUDENT':
        row = fetch_one(
            'SELECT c.card_id '
            'FROM student_card sc '
            'JOIN card c ON c.card_id=sc.card_id '
            'WHERE sc.student_id=%s AND c.status=\'ACTIVE\' '
            'LIMIT 1',
            (user_id,)
        )
        return row['card_id'] if row else None

    if role == 'STAFF':
        row = fetch_one(
            'SELECT c.card_id '
            'FROM staff_card sc '
            'JOIN card c ON c.card_id=sc.card_id '
            'WHERE sc.staff_id=%s AND c.status=\'ACTIVE\' '
            'LIMIT 1',
            (user_id,)
        )
        return row['card_id'] if row else None

    return None


def list_cards_count(status: Optional[str], bound: Optional[int], keyword: Optional[str]) -> int:
    sql = (
        'SELECT COUNT(*) AS c '
        'FROM card c '
        'LEFT JOIN student_card sc ON sc.card_id=c.card_id '
        'LEFT JOIN staff_card tc ON tc.card_id=c.card_id '
        'WHERE 1=1'
    )
    params: List[Any] = []

    if status:
        sql += ' AND c.status=%s'
        params.append(status)

    if keyword:
        sql += ' AND c.card_id=%s'
        params.append(keyword)

    if bound == 1:
        sql += ' AND (sc.card_id IS NOT NULL OR tc.card_id IS NOT NULL)'
    elif bound == 0:
        sql += ' AND (sc.card_id IS NULL AND tc.card_id IS NULL)'

    row = fetch_one(sql, tuple(params))
    return int(row['c']) if row else 0


def list_cards_page(
    status: Optional[str],
    bound: Optional[int],
    keyword: Optional[str],
    offset: int,
    limit: int
) -> List[Dict[str, Any]]:
    # 先做一个 base，计算每张卡的 group_key
    # group_key：
    #   学生：S:<student_id>
    #   教职工：T:<staff_id>
    #   未绑定：Z:<card_id>（每张未绑定卡自成一组）
    sql = (
        'SELECT '
        '  x.card_id, x.status, x.open_time, x.wallet_balance, x.subsidy_balance, '
        '  x.student_id, x.student_name, x.staff_id, x.staff_name, '
        '  g.min_card_id AS group_min_card '
        'FROM ('
        '  SELECT '
        '    c.card_id, c.status, c.open_time, c.wallet_balance, c.subsidy_balance, '
        '    sc.student_id, s.name AS student_name, '
        '    tc.staff_id, t.name AS staff_name, '
        '    CASE '
        '      WHEN sc.student_id IS NOT NULL THEN CONCAT(\'S:\', sc.student_id) '
        '      WHEN tc.staff_id IS NOT NULL THEN CONCAT(\'T:\', tc.staff_id) '
        '      ELSE CONCAT(\'Z:\', c.card_id) '
        '    END AS group_key '
        '  FROM card c '
        '  LEFT JOIN student_card sc ON sc.card_id=c.card_id '
        '  LEFT JOIN student s ON s.student_id=sc.student_id '
        '  LEFT JOIN staff_card tc ON tc.card_id=c.card_id '
        '  LEFT JOIN staff t ON t.staff_id=tc.staff_id '
        '  WHERE 1=1'
        ') x '
        'JOIN ('
        '  SELECT group_key, MIN(card_id) AS min_card_id '
        '  FROM ('
        '    SELECT '
        '      c.card_id AS card_id, '
        '      CASE '
        '        WHEN sc.student_id IS NOT NULL THEN CONCAT(\'S:\', sc.student_id) '
        '        WHEN tc.staff_id IS NOT NULL THEN CONCAT(\'T:\', tc.staff_id) '
        '        ELSE CONCAT(\'Z:\', c.card_id) '
        '      END AS group_key '
        '    FROM card c '
        '    LEFT JOIN student_card sc ON sc.card_id=c.card_id '
        '    LEFT JOIN staff_card tc ON tc.card_id=c.card_id '
        '  ) y '
        '  GROUP BY group_key '
        ') g ON g.group_key = x.group_key '
    )

    params: List[Any] = []

    # 过滤条件要作用在外层 x 上（因为你要联表显示姓名）
    if status:
        sql += ' WHERE x.status=%s'
        params.append(status)
        where_started = True
    else:
        where_started = False

    def _add_cond(cond: str, p: Optional[Any] = None):
        nonlocal sql, params, where_started
        sql += (' AND ' if where_started else ' WHERE ')
        where_started = True
        sql += cond
        if p is not None:
            params.append(p)

    if keyword:
        _add_cond('x.card_id=%s', keyword)

    if bound == 1:
        _add_cond('(x.student_id IS NOT NULL OR x.staff_id IS NOT NULL)')
    elif bound == 0:
        _add_cond('(x.student_id IS NULL AND x.staff_id IS NULL)')

    # 你的排序规则：
    # 1) group_min_card（每组最小 card_id）从小到大
    # 2) group_key（保证稳定）
    # 3) card_id（组内排序）
    sql += ' ORDER BY g.min_card_id ASC, x.group_key ASC, x.card_id ASC LIMIT %s OFFSET %s'
    params.extend([limit, offset])

    rows = fetch_all(sql, tuple(params))

    for r in rows:
        if r.get('student_id'):
            r['bound_role'] = 'STUDENT'
            r['bound_id'] = r.get('student_id')
            r['bound_name'] = r.get('student_name')
        elif r.get('staff_id'):
            r['bound_role'] = 'STAFF'
            r['bound_id'] = r.get('staff_id')
            r['bound_name'] = r.get('staff_name')
        else:
            r['bound_role'] = ''
            r['bound_id'] = ''
            r['bound_name'] = ''
    return rows

def unbind_card(card_id: str) -> int:
    # 解绑：优先删 student_card，再删 staff_card；返回总影响行数
    a = execute('DELETE FROM student_card WHERE card_id=%s', (card_id,))
    b = execute('DELETE FROM staff_card WHERE card_id=%s', (card_id,))
    return a + b