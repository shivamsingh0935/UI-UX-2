from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

data_list = []

@app.route("/add", methods=["POST"])
def add_data():
    item = request.get_json()
    data_list.append(item)
    return jsonify({"message": "saved"})

@app.route("/data", methods=["GET"])
def get_data():
    return jsonify(data_list)

if __name__ == "__main__":
    app.run(port=5000)