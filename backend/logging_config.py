"""Structured JSON logging (Increment 6).

One JSON object per line with a whitelisted field set. Request logs
carry method/path/status/duration/request_id only -- never headers,
query strings, bodies, tokens or other secrets.
"""
import json
import logging
import os
import sys
from datetime import datetime, timezone

_FIELDS = ('request_id', 'method', 'path', 'status', 'duration_ms')


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            'timestamp': datetime.fromtimestamp(
                record.created, tz=timezone.utc).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        for field in _FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info and record.exc_info[0] is not None:
            payload['exception'] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging(app=None):
    """Attach a single JSON stream handler (idempotent per app)."""
    level_name = 'INFO'
    if app is not None:
        level_name = str(app.config.get('LOG_LEVEL')
                         or os.environ.get('LOG_LEVEL', 'INFO'))
        if app.extensions.get('lasak_json_logging'):
            return app.logger
        app.extensions['lasak_json_logging'] = True
    level = getattr(logging, level_name.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler.setLevel(level)
    root = logging.getLogger()
    root.handlers = [h for h in root.handlers
                     if not getattr(h, '_lasak_json', False)]
    handler._lasak_json = True
    root.addHandler(handler)
    root.setLevel(level)
    if app is not None:
        app.logger.handlers = []
        app.logger.propagate = True
        app.logger.setLevel(level)
        return app.logger
    return root
