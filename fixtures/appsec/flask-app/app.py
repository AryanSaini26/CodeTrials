from flask import Flask

app = Flask(__name__)


@app.route("/login", methods=["POST"])
def login():
    return "ok"


@app.route("/orders/<order_id>")
def get_order(order_id):
    return load_order(order_id)
