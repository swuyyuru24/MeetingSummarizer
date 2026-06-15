"""WSGI entry point.

Run locally:      flask --app wsgi run --debug
Run with gunicorn: gunicorn wsgi:app
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
