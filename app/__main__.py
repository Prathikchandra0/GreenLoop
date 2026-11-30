"""
Start the GreenLoop app:  python -m app   then open http://127.0.0.1:5000

Optional:  python -m app --db app/data/demo.db
  uses a separate database, e.g. for demos and screenshots, so practice runs
  never mix with real pilot responses in app/data/pilot.db.
"""

import argparse

from app import create_app

HOST, PORT, DEBUG = "127.0.0.1", 5000, False   # local machine only, debug OFF

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="GreenLoop pilot app (offline)")
    ap.add_argument("--db", default=None, help="SQLite file to use (default: app/data/pilot.db)")
    args = ap.parse_args()
    create_app(db_path=args.db).run(host=HOST, port=PORT, debug=DEBUG)
