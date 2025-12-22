from typing import Any, Dict, List, Optional, Tuple
from db import fetch_all, fetch_one, execute


def list_units() -> List[Dict[str, Any]]:
    return fetch_all(
        'SELECT unit_id, unit_name FROM unit ORDER BY unit_id ASC',
        ()
    )


def student_exists(student_id: str) -> bool:
    row = fetch_one('SELECT 1 FROM student WHERE student_id=%s', (student_id,))
    return row is not None


def staff_exists(staff_id: str) -> bool:
    row = fetch_one('SELECT 1 FROM staff WHERE staff_id=%s', (staff_id,))
    return row is not None


def staff_id_number_exists(id_number: str) -> bool:
    row = fetch_one('SELECT 1 FROM staff WHERE id_number=%s', (id_number,))
    return row is not None
