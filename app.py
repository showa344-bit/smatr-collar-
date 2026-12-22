import os
import sqlite3
from typing import Any

from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database.sql")
INDEX_PATH = os.path.join(BASE_DIR, "kalung sapi pintar.html")

app = Flask(__name__)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response


@app.route("/api/<path:dummy>", methods=["OPTIONS"])
def api_options(dummy: str):
    return "", 204


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_db()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
        conn.executescript(schema_file.read())

    owner = conn.execute(
        "SELECT id FROM owners WHERE username = ?",
        ("pemilikkandang",),
    ).fetchone()

    if owner is None:
        conn.execute(
            "INSERT INTO owners (username, password_hash, full_name, farm_name) VALUES (?, ?, ?, ?)",
            ("pemilikkandang", "KandangA01", "Pemilik Kandang", "Kandang Sapi Makmur"),
        )

    if conn.execute("SELECT COUNT(*) FROM cattle").fetchone()[0] == 0:
        default_owner = conn.execute(
            "SELECT id FROM owners WHERE username = ?",
            ("pemilikkandang",),
        ).fetchone()[0]

        sample_cattle = [
            ("SP-101", "Sapi A-01", "Sapi Potong", "Kandang Utara", 39.2, 72, "Online", default_owner),
            ("SP-114", "Sapi B-02", "Sapi Perah", "Kandang Selatan", 38.4, 68, "Online", default_owner),
            ("SP-118", "Sapi C-05", "Sapi Potong", "Kandang Timur", 40.6, 81, "Online", default_owner),
            ("SP-126", "Sapi D-09", "Sapi Perah", "Kandang Barat", 35.8, 62, "Offline", default_owner),
        ]

        conn.executemany(
            "INSERT INTO cattle (cattle_code, name, type, location, temperature, pulse, collar_status, owner_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            sample_cattle,
        )

    if conn.execute("SELECT COUNT(*) FROM system_settings").fetchone()[0] == 0:
        owner_id = conn.execute("SELECT id FROM owners WHERE username = ?", ("pemilikkandang",)).fetchone()[0]
        conn.execute(
            "INSERT INTO system_settings (owner_id, temp_low_limit, temp_high_limit, sms_alert, whatsapp_alert, sensor_temp, sensor_pulse, gps_tracking, auto_sync) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (owner_id, 36.5, 39.5, 1, 1, 1, 1, 1, 1),
        )

    if conn.execute("SELECT COUNT(*) FROM sensor_history").fetchone()[0] == 0:
        cattle_rows = conn.execute("SELECT id, temperature, pulse FROM cattle").fetchall()
        history_rows = []
        for row in cattle_rows:
            for minute_offset in range(1, 5):
                temp = float(row["temperature"]) + (minute_offset * 0.2)
                pulse = int(row["pulse"]) + minute_offset * 2
                history_rows.append((row["id"], temp, pulse, 100 - minute_offset * 5, 80 - minute_offset * 2))

        if history_rows:
            conn.executemany(
                "INSERT INTO sensor_history (cattle_id, temperature, pulse, battery_level, signal_strength) VALUES (?, ?, ?, ?, ?)",
                history_rows,
            )

    if conn.execute("SELECT COUNT(*) FROM iot_devices").fetchone()[0] == 0:
        owner_id = conn.execute("SELECT id FROM owners WHERE username = ?", ("pemilikkandang",)).fetchone()[0]
        conn.execute(
            "INSERT INTO iot_devices (owner_id, device_id, device_name, api_key, status, last_seen) VALUES (?, ?, ?, ?, ?, datetime('now'))",
            (owner_id, "ESP32-KANDANG-01", "ESP32 Kandang Utama", "iot-kandang-2026", "Online"),
        )

    conn.commit()
    conn.close()


def get_status_for_cow(temp: float, pulse: int) -> str:
    if temp > 39.5:
        return "Suhu Tinggi"
    if temp < 36.5:
        return "Suhu Rendah"
    if pulse > 80:
        return "Cemas"
    return "Normal"


def serialize_cow(row: sqlite3.Row) -> dict[str, Any]:
    temp = float(row["temperature"])
    pulse = int(row["pulse"])
    status = get_status_for_cow(temp, pulse)
    return {
        "id": row["id"],
        "cattle_code": row["cattle_code"],
        "name": row["name"],
        "type": row["type"],
        "location": row["location"],
        "temperature": round(temp, 1),
        "pulse": pulse,
        "status": status,
        "collar": row["collar_status"],
        "last_update": row["last_update"],
    }


@app.route("/")
@app.route("/kalung-sapi-pintar.html")
@app.route("/kalung sapi pintar.html")
@app.route("/index.html")
def serve_index():
    return send_from_directory(BASE_DIR, "kalung sapi pintar.html")


@app.route("/style.css")
def serve_css():
    return send_from_directory(BASE_DIR, "style.css")


@app.route("/script.js")
def serve_js():
    return send_from_directory(BASE_DIR, "script.js")


@app.route("/manifest.webmanifest")
def serve_manifest():
    return send_from_directory(BASE_DIR, "manifest.webmanifest")


@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok"})


@app.route("/api/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True) or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()

    conn = get_db()
    owner = conn.execute(
        "SELECT id, username, full_name, farm_name FROM owners WHERE username = ? AND password_hash = ?",
        (username, password),
    ).fetchone()
    conn.close()

    if owner is None:
        return jsonify({"success": False, "message": "Username atau password salah."}), 401

    return jsonify(
        {
            "success": True,
            "user": {
                "id": owner["id"],
                "username": owner["username"],
                "full_name": owner["full_name"],
                "farm_name": owner["farm_name"],
            },
        }
    )


@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) AS total FROM cattle").fetchone()["total"]
    normal = conn.execute(
        "SELECT COUNT(*) AS total FROM cattle WHERE temperature BETWEEN 36.5 AND 39.5 AND pulse <= 80"
    ).fetchone()["total"]
    online = conn.execute("SELECT COUNT(*) AS total FROM cattle WHERE collar_status = 'Online'").fetchone()["total"]
    alerts = conn.execute(
        "SELECT COUNT(*) AS total FROM cattle WHERE temperature > 39.5 OR temperature < 36.5 OR pulse > 80"
    ).fetchone()["total"]

    avg_temp = conn.execute("SELECT ROUND(AVG(temperature), 1) AS avg_temp FROM cattle").fetchone()["avg_temp"]
    avg_pulse = conn.execute("SELECT ROUND(AVG(pulse), 0) AS avg_pulse FROM cattle").fetchone()["avg_pulse"]

    raw_rows = conn.execute(
        "SELECT * FROM cattle ORDER BY last_update DESC"
    ).fetchall()
    conn.close()

    cattle = [serialize_cow(row) for row in raw_rows]
    collars = [
        {
            "name": item["name"],
            "status": item["collar"],
            "last_update": item["last_update"],
        }
        for item in cattle
    ]
    warnings = [
        {
            "name": item["name"],
            "message": f"{item['status']} · Suhu {item['temperature']}°C",
            "kind": "alert" if item["status"] in {"Suhu Tinggi", "Suhu Rendah"} else "warning",
        }
        for item in cattle
        if item["status"] in {"Suhu Tinggi", "Suhu Rendah", "Cemas"}
    ]

    if not warnings:
        warnings = [{"name": "Tidak ada peringatan", "message": "Semua sapi dalam kondisi normal.", "kind": "info"}]

    return jsonify(
        {
            "total": total,
            "normal": normal,
            "online": online,
            "alerts": alerts,
            "avg_temp": avg_temp or 0,
            "avg_pulse": avg_pulse or 0,
            "collars": collars,
            "warnings": warnings,
            "iot_status": "Online" if online > 0 else "Offline",
        }
    )


@app.route("/api/analytics", methods=["GET"])
def analytics():
    conn = get_db()
    rows = conn.execute(
        "SELECT name, temperature, pulse FROM cattle ORDER BY id ASC"
    ).fetchall()
    conn.close()

    series = [
        {
            "label": row["name"],
            "value": round(float(row["temperature"]), 1),
            "pulse": int(row["pulse"]),
        }
        for row in rows
    ]

    return jsonify({"series": series})


@app.route("/api/logs", methods=["GET"])
def sensor_logs():
    conn = get_db()
    rows = conn.execute(
        """
        SELECT s.id, c.name AS cattle_name, s.temperature, s.pulse, s.battery_level, s.signal_strength, s.created_at
        FROM sensor_history s
        JOIN cattle c ON c.id = s.cattle_id
        ORDER BY s.created_at DESC
        LIMIT 20
        """
    ).fetchall()
    conn.close()

    return jsonify({
        "logs": [
            {
                "id": row["id"],
                "cattle_name": row["cattle_name"],
                "temperature": float(row["temperature"]),
                "pulse": int(row["pulse"]),
                "battery_level": int(row["battery_level"]),
                "signal_strength": int(row["signal_strength"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    })


@app.route("/api/cattle", methods=["GET", "POST"])
def cattle_collection():
    if request.method == "GET":
        conn = get_db()
        rows = conn.execute("SELECT * FROM cattle ORDER BY id ASC").fetchall()
        conn.close()
        return jsonify({"cattle": [serialize_cow(row) for row in rows]})

    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    cattle_code = str(payload.get("cattle_code", "")).strip()
    cattle_type = str(payload.get("type", "")).strip() or "Sapi Potong"
    location = str(payload.get("location", "")).strip()

    if not name or not cattle_code or not location:
        return jsonify({"success": False, "message": "Nama sapi, kode sapi, dan lokasi wajib diisi."}), 400

    conn = get_db()
    try:
        cursor = conn.execute(
            "INSERT INTO cattle (cattle_code, name, type, location, temperature, pulse, collar_status, last_update) VALUES (?, ?, ?, ?, 38.5, 70, 'Online', datetime('now'))",
            (cattle_code, name, cattle_type, location),
        )
        conn.commit()
        new_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM cattle WHERE id = ?", (new_id,)).fetchone()
        return jsonify({"success": True, "cow": serialize_cow(row)})
    finally:
        conn.close()


@app.route("/api/cattle/<int:cattle_id>", methods=["DELETE"])
def delete_cattle(cattle_id: int):
    conn = get_db()
    try:
        conn.execute("DELETE FROM cattle WHERE id = ?", (cattle_id,))
        conn.commit()
        return jsonify({"success": True})
    finally:
        conn.close()


@app.route("/api/settings", methods=["GET", "PUT"])
def settings():
    conn = get_db()
    owner = conn.execute("SELECT id FROM owners WHERE username = ?", ("pemilikkandang",)).fetchone()
    owner_id = owner["id"] if owner else 1

    if request.method == "GET":
        row = conn.execute("SELECT * FROM system_settings WHERE owner_id = ? ORDER BY id DESC LIMIT 1", (owner_id,)).fetchone()
        conn.close()
        if row is None:
            fallback = {
                "temp_low_limit": 36.5,
                "temp_high_limit": 39.5,
                "sms_alert": 1,
                "whatsapp_alert": 1,
                "sensor_temp": 1,
                "sensor_pulse": 1,
                "gps_tracking": 1,
                "auto_sync": 1,
            }
            return jsonify(fallback)

        return jsonify(
            {
                "temp_low_limit": float(row["temp_low_limit"]),
                "temp_high_limit": float(row["temp_high_limit"]),
                "sms_alert": bool(row["sms_alert"]),
                "whatsapp_alert": bool(row["whatsapp_alert"]),
                "sensor_temp": bool(row["sensor_temp"]),
                "sensor_pulse": bool(row["sensor_pulse"]),
                "gps_tracking": bool(row["gps_tracking"]),
                "auto_sync": bool(row["auto_sync"]),
            }
        )

    payload = request.get_json(silent=True) or {}
    conn.execute(
        "INSERT INTO system_settings (owner_id, temp_low_limit, temp_high_limit, sms_alert, whatsapp_alert, sensor_temp, sensor_pulse, gps_tracking, auto_sync) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            owner_id,
            float(payload.get("temp_low_limit", 36.5)),
            float(payload.get("temp_high_limit", 39.5)),
            int(bool(payload.get("sms_alert", True))),
            int(bool(payload.get("whatsapp_alert", True))),
            int(bool(payload.get("sensor_temp", True))),
            int(bool(payload.get("sensor_pulse", True))),
            int(bool(payload.get("gps_tracking", True))),
            int(bool(payload.get("auto_sync", True))),
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/iot/status", methods=["GET", "POST"])
def iot_status():
    conn = get_db()
    owner = conn.execute("SELECT id FROM owners WHERE username = ?", ("pemilikkandang",)).fetchone()
    owner_id = owner["id"] if owner else 1

    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        device_id = str(payload.get("device_id", "ESP32-KANDANG-01")).strip()
        device_name = str(payload.get("device_name", "ESP32 Kandang Utama")).strip() or "ESP32 Kandang Utama"
        api_key = str(payload.get("api_key", "iot-kandang-2026")).strip() or "iot-kandang-2026"

        existing = conn.execute(
            "SELECT id FROM iot_devices WHERE device_id = ?",
            (device_id,),
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE iot_devices SET device_name = ?, api_key = ?, status = 'Online', last_seen = datetime('now') WHERE device_id = ?",
                (device_name, api_key, device_id),
            )
        else:
            conn.execute(
                "INSERT INTO iot_devices (owner_id, device_id, device_name, api_key, status, last_seen) VALUES (?, ?, ?, ?, 'Online', datetime('now'))",
                (owner_id, device_id, device_name, api_key),
            )
        conn.commit()

    row = conn.execute(
        "SELECT device_id, device_name, api_key, status, last_seen FROM iot_devices WHERE owner_id = ? ORDER BY last_seen DESC LIMIT 1",
        (owner_id,),
    ).fetchone()
    conn.close()

    if row is None:
        return jsonify({
            "device_id": "ESP32-KANDANG-01",
            "device_name": "ESP32 Kandang Utama",
            "api_key": "iot-kandang-2026",
            "status": "Offline",
            "last_seen": None,
        })

    return jsonify({
        "device_id": row["device_id"],
        "device_name": row["device_name"],
        "api_key": row["api_key"],
        "status": row["status"],
        "last_seen": row["last_seen"],
    })


@app.route("/api/iot/data", methods=["POST"])
def receive_iot_data():
    payload = request.get_json(silent=True) or {}
    device_id = str(payload.get("device_id", "")).strip()
    api_key = str(payload.get("api_key", "")).strip()
    cattle_code = str(payload.get("cattle_code", "")).strip()
    temperature = float(payload.get("temperature", 0.0) or 0.0)
    pulse = int(payload.get("pulse", 0) or 0)
    battery_level = int(payload.get("battery_level", 100) or 100)
    signal_strength = int(payload.get("signal_strength", 80) or 80)

    if not device_id or not api_key:
        return jsonify({"success": False, "message": "device_id dan api_key wajib diisi."}), 400

    conn = get_db()
    device = conn.execute(
        "SELECT id, device_id, api_key FROM iot_devices WHERE device_id = ? AND api_key = ?",
        (device_id, api_key),
    ).fetchone()

    if device is None:
        conn.close()
        return jsonify({"success": False, "message": "Kunci perangkat tidak valid."}), 401

    cattle = None
    if cattle_code:
        cattle = conn.execute("SELECT * FROM cattle WHERE cattle_code = ?", (cattle_code,)).fetchone()

    if cattle is None:
        cattle = conn.execute("SELECT * FROM cattle ORDER BY id ASC LIMIT 1").fetchone()

    if cattle is None:
        conn.close()
        return jsonify({"success": False, "message": "Data sapi tidak ditemukan."}), 404

    conn.execute(
        "UPDATE cattle SET temperature = ?, pulse = ?, collar_status = 'Online', last_update = datetime('now') WHERE id = ?",
        (temperature, pulse, cattle["id"]),
    )
    conn.execute(
        "INSERT INTO sensor_history (cattle_id, temperature, pulse, battery_level, signal_strength) VALUES (?, ?, ?, ?, ?)",
        (cattle["id"], temperature, pulse, battery_level, signal_strength),
    )
    conn.execute(
        "UPDATE iot_devices SET status = 'Online', last_seen = datetime('now') WHERE device_id = ?",
        (device_id,),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Data IoT berhasil diterima.",
        "cattle_code": cattle["cattle_code"],
        "temperature": temperature,
        "pulse": pulse,
    })


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "5050"))
    app.run(host="0.0.0.0", port=port, debug=True)
