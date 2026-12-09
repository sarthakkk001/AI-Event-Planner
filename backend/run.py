import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    use_dev_server = os.getenv("USE_FLASK_DEV_SERVER", "false").lower() == "true"

    if use_dev_server:
        app.run(host="0.0.0.0", port=port, debug=app.config.get("DEBUG", False))
    else:
        from waitress import serve

        print(f"Serving Agent Trio API (Waitress WSGI) on http://0.0.0.0:{port}")
        serve(app, host="0.0.0.0", port=port, threads=8)
