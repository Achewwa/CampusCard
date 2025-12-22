from functools import wraps
from flask import session, redirect, url_for, abort

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('role') or not session.get('user_id'):
            return redirect(url_for('auth.login_get'))
        return fn(*args, **kwargs)
    return wrapper

def require_roles(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            role = session.get('role')
            if role not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return deco