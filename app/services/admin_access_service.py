from typing import Any, Dict, List, Optional, Tuple

from db import fetch_all, fetch_one, execute


# ---------- building ----------
def list_buildings() -> List[Dict[str, Any]]:
    sql = '''
        SELECT b.building_id, b.building_name,
               (SELECT COUNT(*) FROM access_point ap WHERE ap.building_id = b.building_id) AS access_point_cnt
        FROM building b
        ORDER BY b.building_id ASC
    '''
    return fetch_all(sql, ())


def get_building(building_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one('SELECT building_id, building_name FROM building WHERE building_id = %s', (building_id,))


def create_building(building_name: str) -> None:
    execute('INSERT INTO building (building_name) VALUES (%s)', (building_name.strip(),))


def update_building(building_id: int, building_name: str) -> None:
    execute('UPDATE building SET building_name = %s WHERE building_id = %s', (building_name.strip(), building_id))


def can_delete_building(building_id: int) -> Tuple[bool, str]:
    row = fetch_one('SELECT COUNT(*) AS c FROM access_point WHERE building_id = %s', (building_id,))
    if row and int(row['c']) > 0:
        return False, '该建筑下存在门禁点，无法删除'
    return True, ''


def delete_building(building_id: int) -> None:
    execute('DELETE FROM building WHERE building_id = %s', (building_id,))


# ---------- access_point ----------
def list_access_points() -> List[Dict[str, Any]]:
    sql = '''
        SELECT ap.access_point_id,
               ap.point_name,
               b.building_id, b.building_name,
               u.unit_id, u.unit_name
        FROM access_point ap
        JOIN building b ON b.building_id = ap.building_id
        JOIN unit u ON u.unit_id = ap.unit_id
        ORDER BY ap.access_point_id ASC
    '''
    return fetch_all(sql, ())


def get_access_point(access_point_id: int) -> Optional[Dict[str, Any]]:
    sql = '''
        SELECT ap.access_point_id, ap.building_id, ap.point_name, ap.unit_id
        FROM access_point ap
        WHERE ap.access_point_id = %s
    '''
    return fetch_one(sql, (access_point_id,))


def create_access_point(building_id: int, point_name: str, unit_id: int) -> None:
    sql = 'INSERT INTO access_point (building_id, point_name, unit_id) VALUES (%s, %s, %s)'
    execute(sql, (building_id, point_name.strip(), unit_id))


def update_access_point(access_point_id: int, building_id: int, point_name: str, unit_id: int) -> None:
    sql = '''
        UPDATE access_point
        SET building_id = %s, point_name = %s, unit_id = %s
        WHERE access_point_id = %s
    '''
    execute(sql, (building_id, point_name.strip(), unit_id, access_point_id))


def can_delete_access_point(access_point_id: int) -> Tuple[bool, str]:
    row = fetch_one('SELECT COUNT(*) AS c FROM access_rule WHERE access_point_id = %s', (access_point_id,))
    if row and int(row['c']) > 0:
        return False, '该门禁点已配置门禁规则（access_rule），无法删除'
    # 如果你还有 access_event / access_log 表，也可在这里加引用检查
    return True, ''


def delete_access_point(access_point_id: int) -> None:
    execute('DELETE FROM access_point WHERE access_point_id = %s', (access_point_id,))

def list_access_rules_by_point(access_point_id: int) -> List[Dict[str, Any]]:
    return fetch_all(
        """
        SELECT
          ar.rule_id, ar.rule_type, ar.enabled, ar.rule_name,
          ar.card_id,
          ar.person_type, ar.unit_id, u.unit_name,
          ar.gender, ar.direction,
          ar.start_time, ar.end_time, ar.days_mask,
          ar.created_at, ar.updated_at
        FROM access_rule ar
        LEFT JOIN unit u ON u.unit_id = ar.unit_id
        WHERE ar.access_point_id=%s
            AND ar.rule_type IN ('BLACKLIST','TIME_WINDOW')
        ORDER BY
          FIELD(ar.rule_type, 'DEFAULT_DENY', 'BLACKLIST', 'TIME_WINDOW'),
          ar.enabled DESC,
          ar.rule_id ASC
        """,
        (access_point_id,)
    )


def can_delete_access_rule(rule_id: int) -> bool:
    row = fetch_one(
        "SELECT 1 AS x FROM access_event WHERE rule_id=%s LIMIT 1",
        (rule_id,)
    )
    return row is None


def create_blacklist_rule(access_point_id: int, card_id: str, rule_name: str, enabled: int = 1) -> int:
    n = execute(
        """
        INSERT INTO access_rule(rule_type, enabled, rule_name, access_point_id, card_id)
        VALUES('BLACKLIST', %s, %s, %s, %s)
        """,
        (enabled, rule_name, access_point_id, card_id)
    )
    return n


def update_blacklist_rule(rule_id: int, rule_name: str, enabled: int, card_id: str) -> int:
    return execute(
        """
        UPDATE access_rule
        SET rule_name=%s, enabled=%s, card_id=%s
        WHERE rule_id=%s AND rule_type='BLACKLIST'
        """,
        (rule_name, enabled, card_id, rule_id)
    )


def create_time_window_rule(
    access_point_id: int,
    rule_name: str,
    enabled: int,
    person_type: str,
    unit_id: Optional[int],
    gender: str,
    direction: str,
    start_time: str,
    end_time: str,
    days_mask: int,
) -> int:
    return execute(
        """
        INSERT INTO access_rule(
          rule_type, enabled, rule_name, access_point_id,
          person_type, unit_id, gender, direction,
          start_time, end_time, days_mask
        )
        VALUES(
          'TIME_WINDOW', %s, %s, %s,
          %s, %s, %s, %s,
          %s, %s, %s
        )
        """,
        (enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
    )


def update_time_window_rule(
    rule_id: int,
    rule_name: str,
    enabled: int,
    person_type: str,
    unit_id: Optional[int],
    gender: str,
    direction: str,
    start_time: str,
    end_time: str,
    days_mask: int,
) -> int:
    return execute(
        """
        UPDATE access_rule
        SET
          rule_name=%s, enabled=%s,
          person_type=%s, unit_id=%s, gender=%s, direction=%s,
          start_time=%s, end_time=%s, days_mask=%s
        WHERE rule_id=%s AND rule_type='TIME_WINDOW'
        """,
        (rule_name, enabled, person_type, unit_id, gender, direction, start_time, end_time, days_mask, rule_id)
    )


def update_default_deny_meta(rule_id: int, rule_name: str, enabled: int) -> int:
    return execute(
        """
        UPDATE access_rule
        SET rule_name=%s, enabled=%s
        WHERE rule_id=%s AND rule_type='DEFAULT_DENY'
        """,
        (rule_name, enabled, rule_id)
    )


def delete_access_rule(rule_id: int) -> int:
    return execute("DELETE FROM access_rule WHERE rule_id=%s", (rule_id,))