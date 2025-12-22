from typing import Any, Dict, List, Optional
from db import fetch_all, fetch_one, execute


def list_units() -> List[Dict[str, Any]]:
    # 默认 unit 表字段为 unit_id, unit_name
    return fetch_all(
        'SELECT unit_id, unit_name FROM unit ORDER BY unit_id',
        ()
    )


def count_students(unit_id: Optional[int] = None, keyword: Optional[str] = None) -> int:
    sql = '''
        SELECT COUNT(*) AS c
        FROM student s
        JOIN unit u ON u.unit_id = s.unit_id
        WHERE 1=1
    '''
    params: List[Any] = []

    if unit_id is not None:
        sql += ' AND s.unit_id = %s'
        params.append(unit_id)

    if keyword:
        # 关键词策略：学号精确 OR 姓名模糊
        sql += ' AND (s.student_id = %s OR s.name LIKE %s)'
        params.append(keyword)
        params.append(f'%{keyword}%')

    row = fetch_one(sql, tuple(params))
    return int(row['c']) if row else 0


def list_students_page(
    unit_id: Optional[int] = None,
    keyword: Optional[str] = None,
    offset: int = 0,
    limit: int = 30,
) -> List[Dict[str, Any]]:
    sql = '''
        SELECT
            s.student_id,
            s.name,
            s.gender,
            s.phone,
            s.email,
            s.grade,
            s.unit_id,
            u.unit_name,
            s.created_at,
            s.updated_at
        FROM student s
        JOIN unit u ON u.unit_id = s.unit_id
        WHERE 1=1
    '''
    params: List[Any] = []

    if unit_id is not None:
        sql += ' AND s.unit_id = %s'
        params.append(unit_id)

    if keyword:
        sql += ' AND (s.student_id = %s OR s.name LIKE %s)'
        params.append(keyword)
        params.append(f'%{keyword}%')

    sql += ' ORDER BY s.student_id ASC LIMIT %s OFFSET %s'
    params.extend([limit, offset])

    return fetch_all(sql, tuple(params))


def get_student_by_id(student_id: str) -> Optional[dict]:
    return fetch_one(
        'SELECT student_id FROM student WHERE student_id=%s',
        (student_id,)
    )


def create_student(
    student_id: str,
    name: str,
    gender: str,
    phone: str,
    email: str,
    unit_id: int,
    grade: str,
    password_hash: str,
) -> int:
    # phone/email 允许为空，写 NULL 更干净
    phone_val = phone if phone else None
    email_val = email if email else None

    return execute(
        'INSERT INTO student (student_id, name, gender, phone, email, password_hash, unit_id, grade) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
        (student_id, name, gender, phone_val, email_val, password_hash, unit_id, grade)
    )

def get_student_detail(student_id: str) -> Optional[Dict[str, Any]]:
    return fetch_one(
        '''
        SELECT
            s.student_id,
            s.name,
            s.gender,
            s.phone,
            s.email,
            s.unit_id,
            u.unit_name,
            s.grade,
            s.created_at,
            s.updated_at
        FROM student s
        JOIN unit u ON u.unit_id = s.unit_id
        WHERE s.student_id = %s
        ''',
        (student_id,)
    )


def update_student(
    student_id: str,
    name: str,
    gender: str,
    phone: str,
    email: str,
    unit_id: int,
    grade: str,
) -> int:
    phone_val = phone if phone else None
    email_val = email if email else None

    return execute(
        '''
        UPDATE student
        SET name=%s, gender=%s, phone=%s, email=%s, unit_id=%s, grade=%s
        WHERE student_id=%s
        ''',
        (name, gender, phone_val, email_val, unit_id, grade, student_id)
    )

def count_student_cards(student_id: str) -> int:
    # 假设表名为 student_card，字段为 student_id
    row = fetch_one(
        'SELECT COUNT(*) AS c FROM student_card WHERE student_id=%s',
        (student_id,)
    )
    return int(row['c']) if row else 0


def delete_student(student_id: str) -> int:
    return execute(
        'DELETE FROM student WHERE student_id=%s',
        (student_id,)
    )

def list_student_card_ids(student_id: str) -> List[str]:
    rows = fetch_all(
        'SELECT card_id FROM student_card WHERE student_id=%s ORDER BY card_id ASC',
        (student_id,)
    )
    return [r['card_id'] for r in rows]


def list_students_without_cards(limit: int = 50) -> List[Dict[str, Any]]:
    # 无任何绑定记录的学生
    return fetch_all(
        'SELECT s.student_id, s.name, u.unit_name '
        'FROM student s '
        'JOIN unit u ON u.unit_id=s.unit_id '
        'LEFT JOIN student_card sc ON sc.student_id=s.student_id '
        'WHERE sc.student_id IS NULL '
        'ORDER BY s.student_id ASC '
        'LIMIT %s',
        (limit,)
    )