from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/alive")              # GET only; any other method returns 405
def alive():
    return jsonify(status="alive")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
