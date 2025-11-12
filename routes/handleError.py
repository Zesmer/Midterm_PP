from app import app
from flask import jsonify

@app.errorhandler(403)
def error_403(error):
    return jsonify(
        {
            "messages" : "Forbidden: You are not authorized to access this resource",
            "status": 403
        }), 403

@app.errorhandler(404)
def error_404(error):
    return jsonify({
        "messages" : "Page not found",
        "status": 404
    }), 404

@app.errorhandler(500)
def error_500(error):
    return jsonify({
        "messages" : "Internal Server Error",
        "status": 500
    }),500