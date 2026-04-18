from flask import Flask, request
app = Flask(__name__)
OPENAI_API_KEY = "sk-1234567890abcdef1234567890abcdef" # Hardcoded secret

import sqlite3

@app.route("/user")
def get_user():
    user_input = request.args.get("username")
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{user_input}'"
    cursor.execute(query)
    return str(cursor.fetchall())

if __name__ == "__main__":
    app.run()
