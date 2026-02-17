import logging
import os
from config import LOGS_DIRECTORY

os.makedirs(LOGS_DIRECTORY, exist_ok=True)

LOG_FILE_PATH = os.path.join(LOGS_DIRECTORY, "gpdp.log")


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        '%(asctime)s - %(filename)s - %(lineno)s - %(levelname)s: %(message)s'
    )

    file_handler = logging.FileHandler(LOG_FILE_PATH, mode="a")
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    return logger
