import logging
import os
from logging.handlers import TimedRotatingFileHandler

# ── Config ─────────────────────────────────────────────────────────────────────
LOG_DIR  = "logs"                  # folder where log files will be saved
LOG_NAME = "app"                   # base name → logs/app_2026-04-02.log

os.makedirs(LOG_DIR, exist_ok=True)

# ── Build logger (singleton — calling get_logger() multiple times is safe) ─────
def _build_logger() -> logging.Logger:
    logger = logging.getLogger(LOG_NAME)

    if logger.handlers:
        return logger                  # already configured, skip re-init

    logger.setLevel(logging.DEBUG)

    # TimedRotatingFileHandler rotates at midnight and appends the date suffix
    handler = TimedRotatingFileHandler(
        filename    = os.path.join(LOG_DIR, f"{LOG_NAME}.log"),
        when        = "midnight",      # rotate every day at 00:00
        interval    = 1,
        backupCount = 30,              # keep last 30 days, delete older ones
        encoding    = "utf-8",
        utc         = False,           # use server local time; set True for UTC
    )
    handler.suffix = "%Y-%m-%d"        # → app.log.2026-04-02

    formatter = logging.Formatter(
        fmt      = "[%(asctime)s] [%(levelname)s] [%(module)s] %(message)s",
        datefmt  = "%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)

    # Also print to console (remove if you don't want this)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)

    logger.addHandler(handler)
    logger.addHandler(console_handler)

    return logger


# ── Public API ─────────────────────────────────────────────────────────────────
logger = _build_logger()

def log_info(message: str):
    logger.info(message)

def log_warning(message: str):
    logger.warning(message)

def log_error(message: str, exc_info: bool = False):
    """Pass exc_info=True inside an except block to log the full traceback."""
    logger.error(message, exc_info=exc_info)

def log_debug(message: str):
    logger.debug(message)


# ── Usage example ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    log_info("Server started")
    log_debug("Debug mode active")
    log_warning("Low memory warning")

    try:
        x = 1 / 0
    except ZeroDivisionError:
        log_error("Division failed", exc_info=True)   # logs full traceback

    log_info("Done")