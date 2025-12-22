# services/dept_stats_service.py
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from db import fetch_one, fetch_all


def get_staff_unit_id(staff_id: str) -> Optional[str]:
    row = fetch_one('SELECT unit_id FROM staff WHERE staff_id=%s', (staff_id,))
    return row['unit_id'] if row else None


def count_students_in_unit(unit_id: str) -> int:
    row = fetch_one('SELECT COUNT(*) AS c FROM student WHERE unit_id=%s', (unit_id,))
    return int(row['c']) if row else 0


def list_students_in_unit(unit_id: str) -> List[Dict[str, Any]]:
    sql = 'SELECT student_id, name FROM student WHERE unit_id=%s ORDER BY student_id'
    return fetch_all(sql, (unit_id,))

def query_access_stats_for_unit_students(
    unit_id: str,
    start_dt: datetime,
    end_dt: datetime,
) -> List[Dict[str, Any]]:
    sql = '''
        SELECT
            b.building_name AS building_name,
            ap.point_name AS point_name,
            ae.direction AS direction,
            COUNT(*) AS cnt
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        JOIN access_event ae ON ae.card_id = sc.card_id
        JOIN access_point ap ON ap.access_point_id = ae.access_point_id
        JOIN building b ON b.building_id = ap.building_id
        WHERE s.unit_id = %s
          AND ae.decision = 'ALLOW'
          AND ae.event_time >= %s
          AND ae.event_time < %s
        GROUP BY b.building_name, ap.point_name, ae.direction
        ORDER BY b.building_name, ap.point_name, ae.direction
    '''
    return fetch_all(sql, (unit_id, start_dt, end_dt))

def query_txn_stats_for_unit_students(
    unit_id: str,
    start_dt: datetime,
    end_dt: datetime,
) -> List[Dict[str, Any]]:
    # 分组：交易类型、商户（充值显示为“充值”）
    # 指标：笔数、金额合计
    sql = '''
        SELECT
            t.txn_type AS txn_type,
            CASE
                WHEN t.txn_type = 'RECHARGE' THEN '充值'
                ELSE COALESCE(m.merchant_name, '未知商户')
            END AS merchant_name,
            COUNT(*) AS cnt,
            COALESCE(SUM(t.amount), 0) AS total_amount
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        JOIN txn t ON t.card_id = sc.card_id
        LEFT JOIN merchant m ON m.merchant_id = t.merchant_id
        WHERE s.unit_id = %s
          AND t.txn_time >= %s
          AND t.txn_time < %s
        GROUP BY t.txn_type, merchant_name
        ORDER BY t.txn_type, merchant_name
    '''
    return fetch_all(sql, (unit_id, start_dt, end_dt))

def count_access_detail_for_unit_students(
    unit_id: str,
    start_dt: datetime,
    end_dt: datetime,
) -> int:
    sql = '''
        SELECT COUNT(*) AS c
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        JOIN access_event ae ON ae.card_id = sc.card_id
        WHERE s.unit_id = %s
          AND ae.decision = 'ALLOW'
          AND ae.event_time >= %s
          AND ae.event_time < %s
    '''
    row = fetch_one(sql, (unit_id, start_dt, end_dt))
    return int(row['c']) if row else 0


def query_access_detail_for_unit_students_page(
    unit_id: str,
    start_dt: datetime,
    end_dt: datetime,
    offset: int,
    limit: int,
) -> List[Dict[str, Any]]:
    sql = '''
        SELECT
            ae.event_time AS event_time,
            s.student_id AS student_id,
            s.name AS student_name,
            b.building_name AS building_name,
            ap.point_name AS point_name,
            ae.direction AS direction
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        JOIN access_event ae ON ae.card_id = sc.card_id
        JOIN access_point ap ON ap.access_point_id = ae.access_point_id
        JOIN building b ON b.building_id = ap.building_id
        WHERE s.unit_id = %s
          AND ae.decision = 'ALLOW'
          AND ae.event_time >= %s
          AND ae.event_time < %s
        ORDER BY ae.event_time DESC, ae.access_event_id DESC
        LIMIT %s OFFSET %s
    '''
    return fetch_all(sql, (unit_id, start_dt, end_dt, limit, offset))


def count_txn_detail_for_unit_students(
    unit_id: str,
    start_dt: datetime,
    end_dt: datetime,
) -> int:
    sql = '''
        SELECT COUNT(*) AS c
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        JOIN txn t ON t.card_id = sc.card_id
        WHERE s.unit_id = %s
          AND t.txn_time >= %s
          AND t.txn_time < %s
    '''
    row = fetch_one(sql, (unit_id, start_dt, end_dt))
    return int(row['c']) if row else 0


def query_txn_detail_for_unit_students_page(
    unit_id: str,
    start_dt: datetime,
    end_dt: datetime,
    offset: int,
    limit: int,
) -> List[Dict[str, Any]]:
    sql = '''
        SELECT
            t.txn_time AS txn_time,
            s.student_id AS student_id,
            s.name AS student_name,
            t.txn_type AS txn_type,
            CASE
                WHEN t.txn_type = 'RECHARGE' THEN '充值'
                ELSE COALESCE(m.merchant_name, '未知商户')
            END AS merchant_name,
            t.amount AS amount
        FROM student s
        JOIN student_card sc ON sc.student_id = s.student_id
        JOIN txn t ON t.card_id = sc.card_id
        LEFT JOIN merchant m ON m.merchant_id = t.merchant_id
        WHERE s.unit_id = %s
          AND t.txn_time >= %s
          AND t.txn_time < %s
        ORDER BY t.txn_time DESC, t.txn_id DESC
        LIMIT %s OFFSET %s
    '''
    return fetch_all(sql, (unit_id, start_dt, end_dt, limit, offset))