import os
from datetime import datetime
from flask import current_app

def log_operation(user_id: str, operation_type: str) -> None:
    cfg = current_app.config
    log_path = cfg.get('OP_LOG_PATH', os.path.join('logs', 'user_operation_log.txt'))

    os.makedirs(os.path.dirname(log_path), exist_ok=True)

    ts = datetime.now().strftime('%Y/%m/%d %H:%M:%S')
    line = f'{ts} {user_id} {operation_type}\n'

    # 追加写入，绝不覆盖
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(line)
