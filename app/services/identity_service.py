from typing import Optional
from db import fetch_one

def get_card_id_for_user(role: str, user_id: str) -> Optional[str]:
    role = (role or '').upper()

    if role == 'STUDENT':
        row = fetch_one(
            'SELECT card_id FROM student_card WHERE student_id=%s',
            (user_id,)
        )
    elif role == 'STAFF':
        row = fetch_one(
            'SELECT card_id FROM staff_card WHERE staff_id=%s',
            (user_id,)
        )
    else:
        return None

    if not row:
        return None
    return row['card_id']
