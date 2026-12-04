import sys

from util.logging import logger


def healthcheck() -> bool:
    logger.info("Health check passed!")
    sys.exit(0)
