"""
Start the GreenLoop app:  python -m app   then open http://127.0.0.1:5000

Optional:  python -m app --db app/data/demo.db
  uses a separate database, e.g. for demos and screenshots, so practice runs
  never mix with real pilot responses in app/data/pilot.db.
Optional:  python -m app --quiz-per-topic 3
  the original 15-question quiz (default 1: a 5-question check).
Once:      python -m app --create-researcher USERNAME
  adds a researcher account (asks for a password) and exits. This is the ONLY
  way to make a researcher: the website can only create participants.
"""

import argparse
import getpass
import sys
from pathlib import Path

from app import DEFAULT_DB, auth, create_app, db

HOST, PORT, DEBUG = "127.0.0.1", 5000, False   # local machine only, debug OFF


def create_researcher(db_path, username: str) -> int:
    """Ask for a password twice and add a researcher account. Returns 0 if it worked, else 1."""
    if not auth.USERNAME_RE.fullmatch(username):
        print("Use 3 to 20 letters, digits or underscores for the username.")
        return 1
    password = getpass.getpass("Password: ")        # getpass does not show what is typed
    if len(password) < auth.MIN_PASSWORD:
        print(f"Use at least {auth.MIN_PASSWORD} characters for the password.")
        return 1
    if getpass.getpass("Type it again: ") != password:
        print("The two passwords do not match.")
        return 1
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if db.create_user(db_path, username, auth.hash_password(password), role="researcher") is None:
        print("username already taken")
        return 1
    print(f"Researcher account '{username}' created. Start the app and log in with it.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="GreenLoop pilot app (offline)")
    ap.add_argument("--db", default=None, help="SQLite file to use (default: app/data/pilot.db)")
    ap.add_argument("--quiz-per-topic", type=int, choices=[1, 3], default=None,
                    help="1 = 5-question check (default), 3 = the original 15-question quiz")
    ap.add_argument("--create-researcher", metavar="USERNAME", default=None,
                    help="add a researcher account, then exit without starting the app")
    args = ap.parse_args(argv)
    if args.create_researcher is not None:
        return create_researcher(args.db or DEFAULT_DB, args.create_researcher)
    create_app(db_path=args.db, quiz_per_topic=args.quiz_per_topic).run(host=HOST, port=PORT, debug=DEBUG)
    return 0


if __name__ == "__main__":
    sys.exit(main())
