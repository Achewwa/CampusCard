import re
from typing import Any, Dict, List, Optional, Tuple

from db import fetch_all, fetch_one, execute


def list_units() -> List[Dict[str, Any]]:
    return fetch_all(
        'SELECT unit_id, unit_name FROM unit ORDER BY unit_id',
        ()
    )


def count_staff(unit_id: Optional[int] = None, keyword: Optional[str] = None) -> int:
    sql = '''
        SELECT COUNT(*) AS c
        FROM staff s
        JOIN unit u ON u.unit_id = s.unit_id
        WHERE 1=1
    '''
    params: List[Any] = []

    if unit_id is not None:
        sql += ' AND s.unit_id = %s'
        params.append(unit_id)

    if keyword:
        # 工号精确 / 姓名模糊 / 身份证号精确
        sql += ' AND (s.staff_id = %s OR s.name LIKE %s OR s.id_number = %s)'
        params.extend([keyword, f'%{keyword}%', keyword])

    row = fetch_one(sql, tuple(params))
    return int(row['c']) if row else 0


def list_staff_page(
    unit_id: Optional[int] = None,
    keyword: Optional[str] = None,
    offset: int = 0,
    limit: int = 30
) -> List[Dict[str, Any]]:
    sql = '''
        SELECT
            s.staff_id,
            s.name,
            s.gender,
            s.id_number,
            s.phone,
            s.email,
            s.unit_id,
            u.unit_name,
            s.created_at,
            s.updated_at
        FROM staff s
        JOIN unit u ON u.unit_id = s.unit_id
        WHERE 1=1
    '''
    params: List[Any] = []

    if unit_id is not None:
        sql += ' AND s.unit_id = %s'
        params.append(unit_id)

    if keyword:
        sql += ' AND (s.staff_id = %s OR s.name LIKE %s OR s.id_number = %s)'
        params.extend([keyword, f'%{keyword}%', keyword])

    # 排序：工号升序（直观、稳定）
    sql += ' ORDER BY s.staff_id ASC LIMIT %s OFFSET %s'
    params.extend([limit, offset])

    return fetch_all(sql, tuple(params))


def get_staff_by_id(staff_id: str) -> Optional[Dict[str, Any]]:
    return fetch_one(
        'SELECT staff_id, id_number FROM staff WHERE staff_id=%s',
        (staff_id,)
    )


def get_staff_detail(staff_id: str) -> Optional[Dict[str, Any]]:
    return fetch_one(
        '''
        SELECT
            s.staff_id,
            s.name,
            s.gender,
            s.id_number,
            s.phone,
            s.email,
            s.unit_id,
            u.unit_name,
            s.created_at,
            s.updated_at
        FROM staff s
        JOIN unit u ON u.unit_id = s.unit_id
        WHERE s.staff_id = %s
        ''',
        (staff_id,)
    )


def exists_staff_id(staff_id: str) -> bool:
    row = fetch_one('SELECT staff_id FROM staff WHERE staff_id=%s', (staff_id,))
    return bool(row)


def exists_id_number(id_number: str, exclude_staff_id: Optional[str] = None) -> bool:
    if exclude_staff_id:
        row = fetch_one(
            'SELECT staff_id FROM staff WHERE id_number=%s AND staff_id<>%s',
            (id_number, exclude_staff_id)
        )
    else:
        row = fetch_one(
            'SELECT staff_id FROM staff WHERE id_number=%s',
            (id_number,)
        )
    return bool(row)


def create_staff(
    staff_id: str,
    name: str,
    gender: str,
    id_number: str,
    phone: str,
    email: str,
    unit_id: int,
    password_hash: str
) -> int:
    phone_val = phone if phone else None
    email_val = email if email else None

    return execute(
        'INSERT INTO staff (staff_id, name, gender, id_number, phone, email, password_hash, unit_id) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
        (staff_id, name, gender, id_number, phone_val, email_val, password_hash, unit_id)
    )


def update_staff(
    staff_id: str,
    name: str,
    gender: str,
    id_number: str,
    phone: str,
    email: str,
    unit_id: int
) -> int:
    phone_val = phone if phone else None
    email_val = email if email else None

    return execute(
        '''
        UPDATE staff
        SET name=%s, gender=%s, id_number=%s, phone=%s, email=%s, unit_id=%s
        WHERE staff_id=%s
        ''',
        (name, gender, id_number, phone_val, email_val, unit_id, staff_id)
    )


def count_staff_cards(staff_id: str) -> int:
    # 假设表名 staff_card，字段 staff_id
    row = fetch_one(
        'SELECT COUNT(*) AS c FROM staff_card WHERE staff_id=%s',
        (staff_id,)
    )
    return int(row['c']) if row else 0


def delete_staff(staff_id: str) -> int:
    return execute(
        'DELETE FROM staff WHERE staff_id=%s',
        (staff_id,)
    )

def list_staff_card_ids(staff_id: str) -> List[str]:
    rows = fetch_all(
        'SELECT card_id FROM staff_card WHERE staff_id=%s ORDER BY card_id ASC',
        (staff_id,)
    )
    return [r['card_id'] for r in rows]

def list_staff_without_cards(limit: int = 50) -> List[Dict[str, Any]]:
    return fetch_all(
        'SELECT t.staff_id, t.name, u.unit_name '
        'FROM staff t '
        'JOIN unit u ON u.unit_id=t.unit_id '
        'LEFT JOIN staff_card tc ON tc.staff_id=t.staff_id '
        'WHERE tc.staff_id IS NULL '
        'ORDER BY t.staff_id ASC '
        'LIMIT %s',
        (limit,)
    )