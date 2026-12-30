"""Alembic environment. URL from DATABASE_URL (same rules as config.py)
or the alembic.ini default. Does not import app/config secrets."""
import os
import sys
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)
load_dotenv(os.path.join(_BACKEND, '.env'))

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

from models import db  # noqa: E402
import authz  # noqa: E402,F401  (registers revoked_tokens table)
import lasak_models  # noqa: E402,F401  (registers lasak_* tables)
import lasak_activity_models  # noqa: E402,F401  (Increment 3 tables)
import lasak_increment4_models  # noqa: E402,F401  (Increment 4 tables)
import lasak_increment5_models  # noqa: E402,F401  (Increment 5 tables)
import lasak_increment7_models  # noqa: E402,F401  (Increment 7 tables)
import lasak_increment8_models  # noqa: E402,F401  (Increment 8 tables)

target_metadata = db.metadata


def _url():
    url = os.environ.get('DATABASE_URL') or config.get_main_option(
        'sqlalchemy.url')
    if url.startswith('postgres://'):
        url = 'postgresql+psycopg2://' + url[len('postgres://'):]
    elif url.startswith('postgresql://'):
        url = 'postgresql+psycopg2://' + url[len('postgresql://'):]
    return url


def run_migrations_offline():
    context.configure(url=_url(), target_metadata=target_metadata,
                      literal_binds=True, compare_type=True,
                      render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    cfg = config.get_section(config.config_ini_section, {})
    cfg['sqlalchemy.url'] = _url()
    connectable = engine_from_config(cfg, prefix='sqlalchemy.',
                                     poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection,
                          target_metadata=target_metadata,
                          compare_type=True, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
