# scripts/db.py
import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'huangjihao040828',
    'database': 'campus_card',
    'autocommit': False
}

def get_conn():
    return mysql.connector.connect(**DB_CONFIG)

def execute(conn, sql, params=None):
    cur = conn.cursor()
    cur.execute(sql, params or ())
    return cur

def execute_many(conn, sql, params_list):
    cur = conn.cursor()
    cur.executemany(sql, params_list)
    return cur

def commit(conn):
    conn.commit()

def rollback(conn):
    conn.rollback()
