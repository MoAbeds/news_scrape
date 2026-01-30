import json
import feedparser
import newspaper
from openai import OpenAI
import sqlite3
import os
from datetime import datetime

# 1. Configuration
API_KEY = os.getenv("OPENAI_API_KEY") 
client = OpenAI(api_key=API_KEY)

# 2. Database Setup (Simple SQLite)
conn = sqlite3.connect('news.db')
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS news 
             (title TEXT, link TEXT UNIQUE, summary TEXT, date TEXT, tag TEXT)''')
conn.commit()

# 3. The Summarizer Function
def summarize_text(text):
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini", # Cheap and fast
            messages=[
                {"role": "system", "content": "You are a tech news editor. Summarize this article in 3 bullet points focusing on AI and new tools."},
                {"role": "user", "content": text[:4000]} # Limit input length
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return "Error summarizing."

# 4. The Scraper
def run_scraper():
    with open('websites.json', 'r') as f:
        sources = json.load(f)

    for source in sources:
        print(f"Checking {source['name']}...")
        
        # Method A: RSS Feed (More reliable)
        if source.get('rss_url'):
            feed = feedparser.parse(source['rss_url'])
            for entry in feed.entries[:3]: # Get top 3 latest
                process_article(entry.link, source['tag'])
                
        # Method B: Direct Scraping (If no RSS)
        else:
            paper = newspaper.build(source['url'], memoize_articles=False)
            for article in paper.articles[:3]:
                process_article(article.url, source['tag'])

def process_article(url, tag):
    # Check if we already have this link to save money/time
    c.execute("SELECT link FROM news WHERE link=?", (url,))
    if c.fetchone():
        return # Skip existing

    try:
        article = newspaper.Article(url)
        article.download()
        article.parse()
        
        print(f"Summarizing: {article.title}")
        summary = summarize_text(article.text)
        
        c.execute("INSERT INTO news VALUES (?, ?, ?, ?, ?)", 
                  (article.title, url, summary, datetime.now(), tag))
        conn.commit()
    except Exception as e:
        print(f"Failed to process {url}: {e}")

if __name__ == "__main__":
    run_scraper()