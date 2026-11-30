"""Start the GreenLoop app:  python -m app   then open http://127.0.0.1:5000"""

from app import create_app

HOST, PORT, DEBUG = "127.0.0.1", 5000, False   # local machine only, debug OFF

if __name__ == "__main__":
    create_app().run(host=HOST, port=PORT, debug=DEBUG)
