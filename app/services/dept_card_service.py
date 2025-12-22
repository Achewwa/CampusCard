# services/dept_card_service.py
from typing import Any, Dict, List, Optional, Tuple

from db import fetch_one, fetch_all, execute


def get_staff_unit_id(staff_id: str) -> Optional[int]:
    row = fetch_one('SELECT unit_id FROM staff WHERE staff_id=%s', (staff_id,))
    return int(row['unit_id']) if row else None


def find_student_in_unit(unit_id: int, student_id: str) -> Optional[Dict[str, Any]]:
    sql = 'SELECT student_id, name, unit_id FROM student WHERE student_id=%s AND unit_id=%s'
    return fetch_one(sql, (student_id, unit_id))


def list_cards_for_student_in_unit(unit_id: int, student_id: str) -> List[Dict[str, Any]]:
    # 只返回“本学院该学生绑定的卡”
    sql = '''
        SELECT
            c.card_id,
            c.status,
            c.open_time,
            c.wallet_balance,
            c.subsidy_balance
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        JOIN card c ON c.card_id = sc.card_id
        WHERE s.student_id = %s
          AND s.unit_id = %s
        ORDER BY c.open_time DESC, c.card_id
    '''
    return fetch_all(sql, (student_id, unit_id))


def find_card_bound_student_in_unit(unit_id: int, card_id: str) -> Optional[Dict[str, Any]]:
    # 用 card_id 查绑定学生，同时校验该学生属于本学院
    sql = '''
        SELECT
            c.card_id,
            c.status,
            c.open_time,
            c.wallet_balance,
            c.subsidy_balance,
            s.student_id,
            s.name AS student_name,
            s.unit_id
        FROM card c
        JOIN student_card sc ON sc.card_id = c.card_id
        JOIN student s ON s.student_id = sc.student_id
        WHERE c.card_id = %s
          AND s.unit_id = %s
    '''
    return fetch_one(sql, (card_id, unit_id))


def update_card_status_for_student_in_unit(unit_id: int, card_id: str, new_status: str) -> int:
    # 更新前再次确认：card_id 绑定的学生属于本学院（防止绕过前端）
    chk = fetch_one(
        '''
        SELECT 1 AS ok
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        WHERE sc.card_id = %s AND s.unit_id = %s
        ''',
        (card_id, unit_id),
    )
    if not chk:
        return 0

    sql = 'UPDATE card SET status=%s WHERE card_id=%s'
    return execute(sql, (new_status, card_id))
