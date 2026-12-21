# db.py
# Purpose: build a SQLAlchemy engine for the project database WITHOUT any password in code.
# Connection settings come from environment variables (standard libpq names):
#   PGHOST (default localhost), PGPORT (default 5432), PGDATABASE (default tradelens_retail),
#   PGUSER (default postgres), PGPASSWORD (required, never printed).
import os
import sys

from sqlalchemy import create_engine
from sqlalchemy.engine import URL


def get_engine():
    password = os.environ.get('PGPASSWORD')
    if not password:
        sys.exit('ERROR: environment variable PGPASSWORD is not set. Set it in your shell; never write it in a file.')
    url = URL.create(
        drivername='postgresql+psycopg2',
        username=os.environ.get('PGUSER', 'postgres'),
        password=password,
        host=os.environ.get('PGHOST', 'localhost'),
        port=int(os.environ.get('PGPORT', '5432')),
        database=os.environ.get('PGDATABASE', 'tradelens_retail'),
    )
    return create_engine(url)
