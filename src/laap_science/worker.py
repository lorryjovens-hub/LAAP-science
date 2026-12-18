"""Separate process; no arbitrary code, external tools or network calls."""
import os
import time
import logging
import sqlite3
from .store import Store, Conflict
from .jobs import Jobs


def main():
    logging.basicConfig(level=logging.INFO)
    store=Store(os.environ.get('SCIENCE_DB','./data/science.db'))
    store.initialize(); jobs=Jobs(store); jobs.initialize()
    while True:
        try:
            if not jobs.run_once(): time.sleep(1)
        except (Conflict,sqlite3.OperationalError):
            logging.warning('Queue lease or storage contention; retrying')
            time.sleep(1)

if __name__=='__main__': main()
