"""
app/utils/logging.py
Thin wrapper around stdlib logging for consistent configuration.
"""

import logging


def get_logger(name: str) -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    )
    return logging.getLogger(name)
