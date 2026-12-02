from flask import Flask, jsonify
import psycopg
import os

app = Flask(__name__)


@app.route("/")
def home():
    return "Web App - AI5 GD2 N10 - Huy Tuan"


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "project": "ai5gd2n10"
    }), 200


@app.route("/api/db-check")
def db_check():
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"],
            port=5432,
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=5
        ) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                result = cur.fetchone()[0]

        return jsonify({
            "database": "connected",
            "result": result
        }), 200

    except Exception:
        app.logger.exception("Database connection failed")
        return jsonify({
            "database": "disconnected"
        }), 503
