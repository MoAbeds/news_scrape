from fastapi import FastAPI
import sqlite3

app = FastAPI()

@app.get("/news")
def get_news(limit: int = 10):
    conn = sqlite3.connect('news.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM news ORDER BY date DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    return rows