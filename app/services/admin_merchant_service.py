from typing import Any, Dict, List, Optional, Tuple

from db import fetch_all, fetch_one, execute


# ---------- merchant_type ----------
def list_merchant_types() -> List[Dict[str, Any]]:
    sql = '''
        SELECT mt.type_code, mt.type_name,
               (SELECT COUNT(*) FROM merchant m WHERE m.merchant_type = mt.type_code) AS merchant_cnt
        FROM merchant_type mt
        ORDER BY mt.type_code ASC
    '''
    return fetch_all(sql, ())


def get_merchant_type(type_code: str) -> Optional[Dict[str, Any]]:
    return fetch_one('SELECT type_code, type_name FROM merchant_type WHERE type_code = %s', (type_code,))


def create_merchant_type(type_code: str, type_name: str) -> None:
    sql = 'INSERT INTO merchant_type (type_code, type_name) VALUES (%s, %s)'
    execute(sql, (type_code.strip().upper(), type_name.strip()))


def update_merchant_type(type_code: str, type_name: str) -> None:
    execute('UPDATE merchant_type SET type_name = %s WHERE type_code = %s', (type_name.strip(), type_code))


def can_delete_merchant_type(type_code: str) -> Tuple[bool, str]:
    row = fetch_one('SELECT COUNT(*) AS c FROM merchant WHERE merchant_type = %s', (type_code,))
    if row and int(row['c']) > 0:
        return False, '该商户类型下存在商户，无法删除'
    return True, ''


def delete_merchant_type(type_code: str) -> None:
    execute('DELETE FROM merchant_type WHERE type_code = %s', (type_code,))


# ---------- merchant ----------
def list_merchants() -> List[Dict[str, Any]]:
    sql = '''
        SELECT m.merchant_id, m.merchant_name, m.merchant_type, mt.type_name, m.default_fee,
               m.created_at, m.updated_at
        FROM merchant m
        JOIN merchant_type mt ON mt.type_code = m.merchant_type
        ORDER BY m.merchant_id ASC
    '''
    return fetch_all(sql, ())


def get_merchant(merchant_id: int) -> Optional[Dict[str, Any]]:
    sql = '''
        SELECT merchant_id, merchant_name, merchant_type, default_fee
        FROM merchant
        WHERE merchant_id = %s
    '''
    return fetch_one(sql, (merchant_id,))


def create_merchant(merchant_name: str, merchant_type: str, default_fee: str) -> None:
    sql = 'INSERT INTO merchant (merchant_name, merchant_type, default_fee) VALUES (%s, %s, %s)'
    execute(sql, (merchant_name.strip(), merchant_type, default_fee))


def update_merchant(merchant_id: int, merchant_name: str, merchant_type: str, default_fee: str) -> None:
    sql = '''
        UPDATE merchant
        SET merchant_name = %s, merchant_type = %s, default_fee = %s
        WHERE merchant_id = %s
    '''
    execute(sql, (merchant_name.strip(), merchant_type, default_fee, merchant_id))


def can_delete_merchant(merchant_id: int) -> Tuple[bool, str]:
    # 如果你消费流水表叫 txn 并包含 merchant_id/merchant_name，需要按你真实字段改这里
    # row = fetch_one('SELECT COUNT(*) AS c FROM txn WHERE merchant_id = %s', (merchant_id,))
    # if row and int(row['c']) > 0:
    #     return False, '该商户存在消费流水，无法删除'
    return True, ''


def delete_merchant(merchant_id: int) -> None:
    execute('DELETE FROM merchant WHERE merchant_id = %s', (merchant_id,))
