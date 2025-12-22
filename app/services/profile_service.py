# app/services/profile_service.py
from typing import Any, Dict, Optional

from db import fetch_one, execute


def get_my_profile(role: str, user_id: str) -> Optional[Dict[str, Any]]:
    if role == 'STUDENT':
        sql = '''
            SELECT
                s.student_id AS user_id,
                s.name,
                s.gender,
                s.phone,
                s.email,
                s.grade,
                s.unit_id,
                u.unit_name
            FROM student s
            JOIN unit u ON u.unit_id = s.unit_id
            WHERE s.student_id = %s
        '''
        return fetch_one(sql, (user_id,))

    if role == 'STAFF':
        sql = '''
            SELECT
                t.staff_id AS user_id,
                t.name,
                t.gender,
                t.phone,
                t.email,
                t.unit_id,
                u.unit_name
            FROM staff t
            JOIN unit u ON u.unit_id = t.unit_id
            WHERE t.staff_id = %s
        '''
        return fetch_one(sql, (user_id,))

    return None


def update_my_contact(role: str, user_id: str, phone: Optional[str], email: Optional[str]) -> int:
    phone2 = (phone or '').strip() or None
    email2 = (email or '').strip() or None

    if role == 'STUDENT':
        sql = 'UPDATE student SET phone=%s, email=%s WHERE student_id=%s'
        return execute(sql, (phone2, email2, user_id))

    if role == 'STAFF':
        sql = 'UPDATE staff SET phone=%s, email=%s WHERE staff_id=%s'
        return execute(sql, (phone2, email2, user_id))

    return 0


def get_password_hash(role: str, user_id: str) -> Optional[str]:
    if role == 'STUDENT':
        row = fetch_one('SELECT password_hash FROM student WHERE student_id=%s', (user_id,))
    elif role == 'STAFF':
        row = fetch_one('SELECT password_hash FROM staff WHERE staff_id=%s', (user_id,))
    else:
        row = None

    return row['password_hash'] if row else None


def update_password_hash(role: str, user_id: str, new_hash: str) -> int:
    if role == 'STUDENT':
        return execute('UPDATE student SET password_hash=%s WHERE student_id=%s', (new_hash, user_id))

    if role == 'STAFF':
        return execute('UPDATE staff SET password_hash=%s WHERE staff_id=%s', (new_hash, user_id))

    return 0
