from flask import Blueprint, render_template, session, request, redirect, flash
from utils.decorators import login_required
from db import fetch_one

bp = Blueprint('main', __name__)

@bp.get('/')
@login_required
def dashboard():
    unit_id = session.get('unit_id')
    unit_name = None
    if unit_id is not None:
        row = fetch_one('SELECT unit_name FROM unit WHERE unit_id=%s', (unit_id,))
        unit_name = row.get('unit_name') if row else None

    return render_template(
        'dashboard.html',
        role=session.get('role'),
        user_id=session.get('user_id'),
        display_name=session.get('display_name'),
        unit_id=unit_id,
        unit_name=unit_name,
    )
