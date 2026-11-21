"""Backend Flask Application for Raksana AI (Anti-Scam & Risk Advisor).

Acts as a clean, secure API and web service wrapper around the existing
deterministic fraud detection engine located in analyze.py.
"""

import os
import sys
import logging
from pathlib import Path
from flask import Flask, request, jsonify, render_template

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("raksana_app")

# Ensure the project directory is in Python sys.path
BASE_DIR = Path(__file__).resolve().parent
FRAUD_DETECTION_DIR = BASE_DIR
if str(FRAUD_DETECTION_DIR) not in sys.path:
    sys.path.insert(0, str(FRAUD_DETECTION_DIR))

# Import existing analyze function and brand domains from analyze.py without modifying it
try:
    from analyze import analyze, BRAND_DOMAINS
    logger.info("Successfully loaded fraud detection engine and brand domains from analyze.py")
except ImportError as err:
    logger.error("Failed to import analyze from %s: %s", FRAUD_DETECTION_DIR, err)
    raise

# Optional AI narrative layer (Hermes Agent API server).
# Scoring stays deterministic; Hermes only rephrases the explanation.
import narrative as narrative_layer

# Initialize Flask application
app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static")
)

# Configuration constants
MAX_MESSAGE_LENGTH = 5000  # Maximum allowed characters for input message


@app.route("/", methods=["GET"])
def index():
    """Render landing page placeholder."""
    return render_template("index.html")


@app.route("/api/health", methods=["GET"])
def health_check():
    """Service health check endpoint."""
    return jsonify({
        "status": "online",
        "service": "Raksana AI Fraud Detection API",
        "version": "1.0.0",
        "hermes_narrative": narrative_layer.is_enabled()
    }), 200


@app.route("/api/brands", methods=["GET"])
def get_brands():
    """Retrieve list of legitimate brands and domains monitored by the system."""
    return jsonify({
        "success": True,
        "brands": BRAND_DOMAINS
    }), 200


@app.route("/api/analyze", methods=["POST"])
@app.route("/analyze", methods=["POST"])
def analyze_message():
    """Analyze incoming text message for fraud & scam risks.

    Expected JSON Payload:
        {
            "message": "Pesan yang dicurigai sebagai scam..."
        }

    Returns:
        JSON response with success flag and actual analyze.py output fields:
        - risk_score: int (0-20)
        - risk_level: str ('RENDAH', 'SEDANG', 'TINGGI')
        - indicators: list of detected risk indicators
        - recommendations: list of recommended mitigation actions
        - masked_message: PII-sanitized message text
    """
    # 1. Validate content type and JSON payload
    if not request.is_json:
        return jsonify({
            "success": False,
            "error": "Content-Type harus berupa 'application/json'."
        }), 400

    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return jsonify({
            "success": False,
            "error": "Body permintaan harus berupa format JSON object yang valid."
        }), 400

    # 2. Validate 'message' field existence
    if "message" not in payload:
        return jsonify({
            "success": False,
            "error": "Field 'message' wajib disertakan dalam request."
        }), 400

    raw_message = payload.get("message")

    # 3. Validate data type
    if not isinstance(raw_message, str):
        return jsonify({
            "success": False,
            "error": "Field 'message' harus berupa tipe data teks (string)."
        }), 400

    # 4. Validate empty / whitespace input
    stripped_message = raw_message.strip()
    if not stripped_message:
        return jsonify({
            "success": False,
            "error": "Pesan tidak boleh kosong."
        }), 400

    # 5. Validate input length limit
    if len(raw_message) > MAX_MESSAGE_LENGTH:
        return jsonify({
            "success": False,
            "error": f"Pesan melebihi batas maksimum {MAX_MESSAGE_LENGTH} karakter."
        }), 400

    # 6. Execute deterministic analysis via existing engine
    try:
        result = analyze(raw_message)

        # 7. Optionally let the Hermes Agent rephrase the explanation.
        #    The score/level/indicators/recommendations above never change;
        #    if Hermes is unavailable the response is still complete.
        ai_narrative = narrative_layer.generate_narrative(result)

        response_payload = {
            "success": True,
            "risk_score": result["risk_score"],
            "risk_level": result["risk_level"],
            "indicators": result["indicators"],
            "recommendations": result["recommendations"],
            "masked_message": result["masked_message"],
            "narrative": None,
            "narrative_engine": None,
            "narrative_model": None,
        }
        if ai_narrative:
            response_payload.update({
                "narrative": ai_narrative["text"],
                "narrative_engine": ai_narrative["engine"],
                "narrative_model": ai_narrative.get("model"),
            })

        return jsonify(response_payload), 200

    except Exception as exc:
        # Log internal error without exposing sensitive system trace to client
        logger.error("Internal processing error during analysis: %s", exc, exc_info=True)
        return jsonify({
            "success": False,
            "error": "Terjadi kesalahan internal pada server saat memproses analisis."
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors with appropriate format."""
    if request.path.startswith("/api/"):
        return jsonify({
            "success": False,
            "error": "Endpoint API tidak ditemukan."
        }), 404
    return render_template("index.html"), 404


@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 Method Not Allowed."""
    if request.path.startswith("/api/"):
        return jsonify({
            "success": False,
            "error": "Metode HTTP tidak diizinkan untuk endpoint ini."
        }), 405
    return "Metode tidak diizinkan", 405


if __name__ == "__main__":
    # Local development server with multi-device / LAN support
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5000))
    logger.info("Starting Raksana AI server on http://%s:%s (Accessible locally and via LAN)", host, port)
    app.run(host=host, port=port, debug=False)
