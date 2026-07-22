"""
app.py — Main Flask Application
================================
This is the entry point of the Weather App. It handles:
  - Serving the home page (search form + history).
  - Processing weather search requests via OpenWeatherMap API.
  - Storing search history in an SQLite database.
  - Displaying weather results or error messages.
"""

import os
import sqlite3
from datetime import datetime

import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify

# ── Load environment variables from .env ──────────────────────
load_dotenv()

# ── Flask app setup ───────────────────────────────────────────
app = Flask(__name__)

# Read the API key from the environment (never hardcoded!)
API_KEY = os.getenv("OPENWEATHER_API_KEY")

# OpenWeatherMap endpoint for current weather
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

# Path to the SQLite database file
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")


# ==============================================================
#  DATABASE HELPERS
# ==============================================================

def get_db_connection():
    """Open a connection to the SQLite database."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row          # return rows as dict-like objects
    return conn


def init_db():
    """Create the search_history table if it does not exist."""
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            city        TEXT    NOT NULL,
            temperature REAL,
            description TEXT,
            humidity    INTEGER,
            icon        TEXT,
            searched_at TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_search(city, temperature, description, humidity, icon):
    """Insert a new search record into the database."""
    conn = get_db_connection()
    conn.execute(
        """INSERT INTO search_history
           (city, temperature, description, humidity, icon, searched_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (city, temperature, description, humidity, icon,
         datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()


def get_history(limit=10):
    """Return the most recent search records (newest first)."""
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM search_history ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows


# ==============================================================
#  ROUTES
# ==============================================================

@app.route("/")
def index():
    """
    Home page — shows the search form and the search history.
    """
    history = get_history()
    return render_template("index.html", history=history)


@app.route("/weather", methods=["POST"])
def weather():
    """
    Receive a city name from the form, query OpenWeatherMap,
    store the result, and render the result page.
    """
    city = request.form.get("city", "").strip()

    # ── Validate input ────────────────────────────────────────
    if not city:
        return render_template("index.html",
                            error="Please enter a city name.",
                            history=get_history())

    # ── Check API key ─────────────────────────────────────────
    if not API_KEY or API_KEY == "your_api_key_here":
        return render_template("index.html",
                            error="API key is not configured. "
                            "Please add your OpenWeatherMap API key "
                            "to the .env file.",
                            history=get_history())

    # ── Call OpenWeatherMap API ────────────────────────────────
    try:
        params = {
            "q": city,
            "appid": API_KEY,
            "units": "metric",       # Celsius
            "lang": "en"
        }
        response = requests.get(BASE_URL, params=params, timeout=10)
        data = response.json()

        # API returns 200 for success
        if response.status_code != 200:
            # e.g. 404 → "city not found"
            message = data.get("message", "City not found.")
            return render_template("index.html",
                                error=f"Error: {message.capitalize()}",
                                history=get_history())

        # ── Extract weather data ──────────────────────────────
        weather_data = {
            "city": data["name"],
            "country": data["sys"]["country"],
            "temperature": round(data["main"]["temp"], 1),
            "feels_like": round(data["main"]["feels_like"], 1),
            "description": data["weather"][0]["description"].capitalize(),
            "humidity": data["main"]["humidity"],
            "wind_speed": round(data["wind"]["speed"], 1),
            "icon": data["weather"][0]["icon"],
            "icon_url": f"https://openweathermap.org/img/wn/{data['weather'][0]['icon']}@2x.png",
        }

        # ── Save to database ─────────────────────────────────
        save_search(
            city=weather_data["city"],
            temperature=weather_data["temperature"],
            description=weather_data["description"],
            humidity=weather_data["humidity"],
            icon=weather_data["icon"],
        )

        return render_template("result.html", weather=weather_data)

    except requests.exceptions.ConnectionError:
        return render_template("index.html",
                               error="Connection error. Please check your "
                                     "internet connection.",
                               history=get_history())
    except requests.exceptions.Timeout:
        return render_template("index.html",
                               error="The request timed out. Please try again.",
                               history=get_history())
    except Exception as e:
        return render_template("index.html",
                               error=f"An unexpected error occurred: {str(e)}",
                               history=get_history())


@app.route("/api/history")
def api_history():
    """
    JSON endpoint — returns search history for the front-end
    to refresh without a full page reload.
    """
    rows = get_history()
    history = [
        {
            "city": row["city"],
            "temperature": row["temperature"],
            "description": row["description"],
            "humidity": row["humidity"],
            "icon": row["icon"],
            "searched_at": row["searched_at"],
        }
        for row in rows
    ]
    return jsonify(history)


@app.route("/api/clear-history", methods=["POST"])
def clear_history():
    """Delete all search history records."""
    conn = get_db_connection()
    conn.execute("DELETE FROM search_history")
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})


# ==============================================================
#  APP ENTRY POINT
# ==============================================================

if __name__ == "__main__":
    init_db()                       # ensure the table exists
    app.run(debug=True, port=5000)  # run on http://127.0.0.1:5000
