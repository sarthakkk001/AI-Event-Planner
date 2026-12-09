from flask import jsonify
from pydantic import ValidationError


class APIError(Exception):
    def __init__(self, message: str, status_code: int = 400, details: dict | list | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        payload = {"error": err.message}
        if err.details is not None:
            payload["details"] = err.details
        return jsonify(payload), err.status_code

    @app.errorhandler(ValidationError)
    def handle_pydantic_error(err: ValidationError):
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "details": [
                        {"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]}
                        for e in err.errors()
                    ],
                }
            ),
            422,
        )

    @app.errorhandler(404)
    def handle_404(_err):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def handle_405(_err):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(429)
    def handle_429(_err):
        return jsonify({"error": "Rate limit exceeded. Please try again shortly."}), 429

    @app.errorhandler(500)
    def handle_500(_err):
        # Never expose stack traces or secrets in responses
        return jsonify({"error": "An internal server error occurred"}), 500
