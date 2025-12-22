from typing import Any, Dict, List, Optional, Tuple

from db import fetch_all, fetch_one, execute


def list_units() -> List[Dict[str, Any]]:
    sql = '''
        SELECT u.unit_id, u.unit_name,
               (SELECT COUNT(*) FROM student s WHERE s.unit_id = u.unit_id) AS student_cnt,
               (SELECT COUNT(*) FROM staff t WHERE t.unit_id = u.unit_id) AS staff_cnt,
               (SELECT COUNT(*) FROM access_point ap WHERE ap.unit_id = u.unit_id) AS access_point_cnt
        FROM unit u
        ORDER BY u.unit_id ASC
    '''
    return fetch_all(sql, ())


def get_unit(unit_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one('SELECT unit_id, unit_name FROM unit WHERE unit_id = %s', (unit_id,))


def create_unit(unit_name: str) -> None:
    execute('INSERT INTO unit (unit_name) VALUES (%s)', (unit_name.strip(),))


def update_unit(unit_id: int, unit_name: str) -> None:
    execute('UPDATE unit SET unit_name = %s WHERE unit_id = %s', (unit_name.strip(), unit_id))


def can_delete_unit(unit_id: int) -> Tuple[bool, str]:
    checks = [
        ('student', 'SELECT COUNT(*) AS c FROM student WHERE unit_id = %s'),
        ('staff', 'SELECT COUNT(*) AS c FROM staff WHERE unit_id = %s'),
        ('access_point', 'SELECT COUNT(*) AS c FROM access_point WHERE unit_id = %s'),
        ('access_rule', 'SELECT COUNT(*) AS c FROM access_rule WHERE unit_id = %s'),
    ]
    for name, sql in checks:
        row = fetch_one(sql, (unit_id,))
        if row and int(row['c']) > 0:
            return False, f'该单位被 {name} 引用，无法删除'
    return True, ''


def delete_unit(unit_id: int) -> None:
    execute('DELETE FROM unit WHERE unit_id = %s', (unit_id,))
