import os
import uuid
import logging
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from flagsmith import Flagsmith

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

FLAG_NAME = "ai_ui_variant"
ALLOWED_VARIANTS = {"ghost_text", "slash_menu"}
ALLOWED_EVENTS = {"ai_suggestion_accepted", "first_ai_used"}

# Best-effort in-memory deduplication of UIDs already converted.
# Note: Resets on application restart. The frontend also dedupes via localStorage.
converted_uids = set()


def is_valid_uuid(val: str) -> bool:
    """Validate that val is a valid UUID string."""
    if not val or not isinstance(val, str):
        return False
    try:
        parsed = uuid.UUID(val)
        return str(parsed) == val.lower()
    except (ValueError, AttributeError):
        return False


def get_flagsmith_client():
    """Initialize Flagsmith client using the server-side environment key."""
    key = os.environ.get("FLAGSMITH_SERVER_KEY") or os.environ.get("FLAGSMITH_ENVIRONMENT_KEY")
    if not key:
        logger.warning("Flagsmith server key not configured.")
        return None
    try:
        return Flagsmith(
            environment_key=key,
            enable_events=True,
        )
    except Exception as e:
        logger.error(f"Failed to initialize Flagsmith client: {e}")
        return None


def create_app(client=None):
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.flagsmith_client = client if client is not None else get_flagsmith_client()

    @app.route("/")
    def index():
        if os.path.exists(os.path.join(app.static_folder or "", "index.html")):
            return app.send_static_file("index.html")
        return jsonify({
            "project": "Toggle Wars",
            "status": "ready",
            "endpoints": ["/api/variant", "/api/event"]
        }), 200

    @app.route("/api/variant", methods=["GET"])
    def get_variant():
        uid = request.args.get("uid")
        if not uid:
            return jsonify({"error": "missing_uid"}), 400
        if not is_valid_uuid(uid):
            return jsonify({"error": "invalid_uid"}), 400

        if not app.flagsmith_client:
            return jsonify({"error": "flagsmith_unavailable"}), 502

        try:
            # Resolves flag for identity and records exposure event
            flag = app.flagsmith_client.get_experiment_flag(
                feature_name=FLAG_NAME,
                identifier=uid,
            )
            # Variant key from experiment or feature value
            variant_val = flag.variant or flag.value
            if variant_val not in ALLOWED_VARIANTS:
                logger.error(f"Invalid flag variant returned: {variant_val}")
                return jsonify({"error": "invalid_flag_config"}), 500

            return jsonify({"variant": variant_val}), 200
        except Exception as e:
            logger.error(f"Flagsmith get_experiment_flag failed: {e}")
            return jsonify({"error": "flagsmith_unavailable"}), 502

    @app.route("/api/event", methods=["POST"])
    def post_event():
        if not request.is_json:
            return jsonify({"error": "invalid_body"}), 400

        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify({"error": "invalid_body"}), 400

        uid = body.get("uid")
        event = body.get("event")

        if not uid or not event:
            return jsonify({"error": "invalid_body"}), 400

        if not is_valid_uuid(uid):
            return jsonify({"error": "invalid_uid"}), 400

        if event not in ALLOWED_EVENTS:
            return jsonify({"error": "unknown_event"}), 400

        # Prevent duplicate first-acceptance event tracking
        if uid in converted_uids:
            logger.info(f"UID {uid} already converted; deduplicated.")
            return ("", 204)

        if not app.flagsmith_client:
            return jsonify({"error": "flagsmith_unavailable"}), 502

        try:
            app.flagsmith_client.track_event(
                event=event,
                identifier=uid,
            )
            converted_uids.add(uid)
            return ("", 204)
        except Exception as e:
            logger.error(f"Flagsmith track_event failed: {e}")
            return jsonify({"error": "flagsmith_unavailable"}), 502

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
