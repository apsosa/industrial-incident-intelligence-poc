"""
app/services/oracle_service.py
Opens and returns a python-oracledb thin-mode connection.

Design note:
  No connection pool for Phase 3 (local POC, low concurrency).
  Each caller opens and closes its own connection explicitly.
  Thin mode requires no Oracle Instant Client installed in the image.
"""

import oracledb

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


def get_connection() -> oracledb.Connection:
    """
    Open and return a new Oracle thin-mode connection.
    Caller is responsible for commit/rollback and closing.
    """
    settings = get_settings()

    dsn = f"{settings.oracle_host}:{settings.oracle_port}/{settings.oracle_service_name}"

    logger.debug("Opening Oracle connection to %s", dsn)

    connection = oracledb.connect(
        user=settings.oracle_user,
        password=settings.oracle_password,
        dsn=dsn,
    )
    return connection
