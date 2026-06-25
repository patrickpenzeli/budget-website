from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
import datetime
import json
import os
import shutil
import socket
import sqlite3


ROOT = Path(__file__).resolve().parent
DB_FILENAME = "Patrik's_Budget_Calculator_DB.db"
LOCAL_DB_PATH = ROOT / DB_FILENAME
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT))
DB_PATH = DATA_DIR / DB_FILENAME
PAY_PER_HOUR = 8.00
MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def ensure_database_file():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists() or DB_PATH == LOCAL_DB_PATH:
        return
    if LOCAL_DB_PATH.exists():
        shutil.copy2(LOCAL_DB_PATH, DB_PATH)


def run_query(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.fetchall()
    finally:
        conn.close()


def ensure_table():
    run_query(
        """
        CREATE TABLE IF NOT EXISTS Earnings
        (earnings INTEGER NOT NULL,
        hours_worked INTEGER NOT NULL,
        month TEXT NOT NULL);
        """
    )
    for month in MONTHS:
        existing = run_query("SELECT 1 FROM Earnings WHERE month = ? LIMIT 1;", (month,))
        if not existing:
            run_query(
                "INSERT INTO Earnings (earnings, hours_worked, month) VALUES (?, ?, ?);",
                (0, 0, month),
            )


def normalise_month(month):
    month = str(month or "").strip().capitalize()
    if month not in MONTHS:
        raise ValueError("Choose a real month name.")
    return month


def parse_time(value):
    try:
        return datetime.datetime.strptime(str(value).strip(), "%H:%M")
    except ValueError as exc:
        raise ValueError("Use 24-hour time, for example 09:30 or 17:45.") from exc


def calculate_minutes(start_time, end_time, break_minutes):
    start = parse_time(start_time)
    end = parse_time(end_time)
    if end < start:
        end += datetime.timedelta(days=1)

    total = int((end - start).total_seconds() / 60) - int(break_minutes)
    if total <= 0:
        raise ValueError("Shift length must be more than the break time.")
    return total


def month_row(month):
    rows = run_query(
        "SELECT month, earnings, hours_worked FROM Earnings WHERE month = ? LIMIT 1;",
        (month,),
    )
    if not rows:
        run_query(
            "INSERT INTO Earnings (earnings, hours_worked, month) VALUES (?, ?, ?);",
            (0, 0, month),
        )
        return {"month": month, "earnings": 0, "hours_worked": 0}
    row = rows[0]
    return {
        "month": row["month"],
        "earnings": float(row["earnings"]),
        "hours_worked": float(row["hours_worked"]),
    }


def all_months():
    rows = run_query(
        """
        SELECT month, earnings, hours_worked
        FROM Earnings
        WHERE month IN ({})
        ORDER BY CASE month
            {}
        END;
        """.format(
            ",".join("?" for _ in MONTHS),
            " ".join(f"WHEN '{month}' THEN {index}" for index, month in enumerate(MONTHS)),
        ),
        tuple(MONTHS),
    )
    return [
        {
            "month": row["month"],
            "earnings": float(row["earnings"]),
            "hours_worked": float(row["hours_worked"]),
        }
        for row in rows
    ]


def totals():
    months = all_months()
    return {
        "months": months,
        "total_earnings": sum(item["earnings"] for item in months),
        "total_hours": sum(item["hours_worked"] for item in months),
        "current_month": datetime.datetime.now().strftime("%B"),
        "pay_per_hour": PAY_PER_HOUR,
    }


def add_shift(payload):
    month = normalise_month(payload.get("month") or datetime.datetime.now().strftime("%B"))
    break_minutes = int(payload.get("break_minutes") or 0)
    pay_per_hour = float(payload.get("pay_per_hour") or PAY_PER_HOUR)
    if break_minutes < 0:
        raise ValueError("Break time cannot be negative.")
    if pay_per_hour <= 0:
        raise ValueError("Pay per hour must be above 0.")

    total_minutes = calculate_minutes(payload.get("start_time"), payload.get("end_time"), break_minutes)
    money_earned = (pay_per_hour / 60) * total_minutes
    current = month_row(month)

    new_hours = current["hours_worked"] + (total_minutes / 60)
    new_earnings = current["earnings"] + money_earned
    run_query(
        """
        UPDATE Earnings
        SET hours_worked = ?,
            earnings = ?
        WHERE month = ?;
        """,
        (new_hours, new_earnings, month),
    )
    return {
        "month": month,
        "minutes_worked": total_minutes,
        "hours_added": total_minutes / 60,
        "earned": money_earned,
        "updated": month_row(month),
        "totals": totals(),
    }


class BudgetHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT / "website", **kwargs)

    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        if self.path == "/api/summary":
            self.send_json(200, totals())
            return
        if self.path.startswith("/api/month/"):
            try:
                month = normalise_month(unquote(self.path.split("/api/month/", 1)[1]))
                self.send_json(200, month_row(month))
            except ValueError as exc:
                self.send_json(400, {"error": str(exc)})
            return
        super().do_GET()

    def do_POST(self):
        if self.path == "/api/shifts":
            try:
                self.send_json(200, add_shift(self.read_json()))
            except (ValueError, json.JSONDecodeError) as exc:
                self.send_json(400, {"error": str(exc)})
            return
        self.send_json(404, {"error": "Not found"})


def local_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def main():
    ensure_database_file()
    ensure_table()
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), BudgetHandler)
    print("Budget website running.")
    print(f"This device: http://localhost:{port}")
    print(f"Other devices on the same Wi-Fi: http://{local_ip()}:{port}")
    print(f"Database file: {DB_PATH}")
    server.serve_forever()


if __name__ == "__main__":
    main()
