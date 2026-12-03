# Task 1.3 - minimal REST API with Flask
# Only one route for now: GET /alive

from flask import Flask, jsonify

app = Flask(__name__)


@app.route("/alive", methods=["GET"])
def alive():
    return jsonify({"status": "alive"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
