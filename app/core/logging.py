import logging
import re
import sys
from typing import Any


SENSITIVE_KEYS_PATTERN = re.compile(
    r'(?:password|secret|token|stripe_secret_key|jwt_secret|card|cvv|account_number|routing_number)=[\'"]?([^\'"\s,]+)[\'"]?',
    re.IGNORECASE,
)


class SensitiveDataFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = SENSITIVE_KEYS_PATTERN.sub(r'\1=***REDACTED***', record.msg)
        if record.args:
            cleaned_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    cleaned_args.append(SENSITIVE_KEYS_PATTERN.sub(r'\1=***REDACTED***', arg))
                else:
                    cleaned_args.append(arg)
            record.args = tuple(cleaned_args)
        return True


def setup_logging(level: int = logging.INFO) -> None:
    logger = logging.getLogger()
    logger.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.formatters.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s"
    )
    handler.setFormatter(formatter)
    handler.addFilter(SensitiveDataFilter())

    logger.handlers = [handler]
