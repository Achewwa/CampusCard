from typing import Any, Dict, Optional
from db import fetch_one

def get_card_funds(card_id: str) -> Optional[Dict[str, Any]]:
    return fetch_one(
        'SELECT card_id, status, wallet_balance, subsidy_balance '
        'FROM card WHERE card_id=%s',
        (card_id,)
    )
