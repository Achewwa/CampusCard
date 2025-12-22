from typing import Any, Dict, List, Optional, Tuple
from db import fetch_all, fetch_one

def count_txns_for_card(
    card_id: str,
    txn_type: Optional[str] = None,
    start_dt: Optional[str] = None,
    end_dt: Optional[str] = None,
) -> int:
    sql = '''
        SELECT COUNT(*) AS c
        FROM txn t
        WHERE t.card_id = %s
    '''
    params: List[Any] = [card_id]

    if txn_type:
        sql += ' AND t.txn_type = %s'
        params.append(txn_type)

    if start_dt:
        sql += ' AND t.txn_time >= %s'
        params.append(start_dt)

    if end_dt:
        sql += ' AND t.txn_time <= %s'
        params.append(end_dt)

    row = fetch_one(sql, tuple(params))
    return int(row['c']) if row else 0


def get_txns_for_card_page(
    card_id: str,
    txn_type: Optional[str] = None,
    start_dt: Optional[str] = None,
    end_dt: Optional[str] = None,
    offset: int = 0,
    limit: int = 30,
) -> List[Dict[str, Any]]:
    sql = '''
        SELECT
            t.txn_id,
            t.txn_time,
            t.txn_type,
            t.amount,
            t.merchant_id,
            CASE
                WHEN t.txn_type = 'RECHARGE' THEN '充值'
                ELSE COALESCE(m.merchant_name, '未知商户')
            END AS merchant_name
        FROM txn t
        LEFT JOIN merchant m ON m.merchant_id = t.merchant_id
        WHERE t.card_id = %s
    '''
    params: List[Any] = [card_id]

    if txn_type:
        sql += ' AND t.txn_type = %s'
        params.append(txn_type)

    if start_dt:
        sql += ' AND t.txn_time >= %s'
        params.append(start_dt)

    if end_dt:
        sql += ' AND t.txn_time <= %s'
        params.append(end_dt)

    sql += ' ORDER BY t.txn_time DESC, t.txn_id DESC LIMIT %s OFFSET %s'
    params.extend([limit, offset])

    return fetch_all(sql, tuple(params))