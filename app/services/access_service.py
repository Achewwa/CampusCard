from typing import Any, Dict, List, Optional, Tuple
from db import fetch_all, fetch_one

def list_buildings() -> List[Dict[str, Any]]:
    return fetch_all(
        'SELECT building_id, building_name FROM building ORDER BY building_name',
        tuple()
    )

def list_access_points(building_id: Optional[int] = None) -> List[Dict[str, Any]]:
    sql = (
        'SELECT ap.access_point_id, ap.point_name, ap.building_id, b.building_name '
        'FROM access_point ap '
        'JOIN building b ON b.building_id = ap.building_id '
    )
    params: List[Any] = []
    if building_id is not None:
        sql += 'WHERE ap.building_id = %s '
        params.append(building_id)
    sql += 'ORDER BY b.building_name, ap.point_name'
    return fetch_all(sql, tuple(params))

def count_access_logs_for_card(
    card_id: str,
    start_dt: Optional[str] = None,
    end_dt: Optional[str] = None,
    building_id: Optional[int] = None,
    access_point_id: Optional[int] = None,
) -> int:
    sql = '''
        SELECT COUNT(*) AS c
        FROM access_event ae
        JOIN access_point ap ON ap.access_point_id = ae.access_point_id
        JOIN building b ON b.building_id = ap.building_id
        WHERE ae.card_id = %s
          AND ae.decision = 'ALLOW'
    '''
    params: List[Any] = [card_id]

    if start_dt:
        sql += ' AND ae.event_time >= %s'
        params.append(start_dt)

    if end_dt:
        sql += ' AND ae.event_time <= %s'
        params.append(end_dt)

    if building_id is not None:
        sql += ' AND ap.building_id = %s'
        params.append(building_id)

    if access_point_id is not None:
        sql += ' AND ae.access_point_id = %s'
        params.append(access_point_id)

    row = fetch_one(sql, tuple(params))
    return int(row['c']) if row else 0


def get_access_logs_for_card_page(
    card_id: str,
    start_dt: Optional[str] = None,
    end_dt: Optional[str] = None,
    building_id: Optional[int] = None,
    access_point_id: Optional[int] = None,
    offset: int = 0,
    limit: int = 30,
) -> List[Dict[str, Any]]:
    sql = '''
        SELECT
            ae.access_event_id,
            ae.event_time,
            ae.direction,
            ap.access_point_id,
            ap.point_name,
            ap.building_id,
            b.building_name
        FROM access_event ae
        JOIN access_point ap ON ap.access_point_id = ae.access_point_id
        JOIN building b ON b.building_id = ap.building_id
        WHERE ae.card_id = %s
          AND ae.decision = 'ALLOW'
    '''
    params: List[Any] = [card_id]

    if start_dt:
        sql += ' AND ae.event_time >= %s'
        params.append(start_dt)

    if end_dt:
        sql += ' AND ae.event_time <= %s'
        params.append(end_dt)

    if building_id is not None:
        sql += ' AND ap.building_id = %s'
        params.append(building_id)

    if access_point_id is not None:
        sql += ' AND ae.access_point_id = %s'
        params.append(access_point_id)

    sql += ' ORDER BY ae.event_time DESC, ae.access_event_id DESC LIMIT %s OFFSET %s'
    params.extend([limit, offset])

    return fetch_all(sql, tuple(params))