import logging
import os
from logging.handlers import TimedRotatingFileHandler


def setup_logging():
    cwd = os.getcwd()
    for dir_name in ['logs', 'data']:
        full_dir = os.path.join(cwd, dir_name)
        if not os.path.exists(full_dir):
            os.makedirs(full_dir)

    handler = TimedRotatingFileHandler(
        filename='logs/app.log',
        when='midnight',
        encoding='utf8',
        interval=1,
        backupCount=7
    )

    logging.basicConfig(
        format='%(levelname)s - %(asctime)s - %(message)s',
        encoding='utf8',
        level=logging.INFO,
        handlers=[handler]
    )
