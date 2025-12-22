from typing import Any, Dict, List, Optional, Tuple
import pymysql
from flask import current_app, g

def get_conn():
    if 'db_conn' in g:
        return g.db_conn

    cfg = current_app.config
    conn = pymysql.connect(
        host=cfg['DB_HOST'],
        port=cfg['DB_PORT'],
        user=cfg['DB_USER'],
        password=cfg['DB_PASSWORD'],
        database=cfg['DB_NAME'],
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )
    g.db_conn = conn
    return conn

def close_conn(e=None):
    conn = g.pop('db_conn', None)
    if conn is not None:
        conn.close()

def fetch_one(sql: str, params: Tuple[Any, ...]) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()

def fetch_all(sql: str, params: Tuple[Any, ...]) -> List[Dict[str, Any]]:
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def execute(sql: str, params: Tuple[Any, ...]) -> int:
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.rowcount

def commit():
    conn = get_conn()
    conn.commit()

def rollback():
    conn = get_conn()
    conn.rollback()
