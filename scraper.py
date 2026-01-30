import json
import feedparser
import newspaper
import google.generativeai as genai
import sqlite3
import os
import time
from datetime import datetime

# 1. Configuration
# Get your key here: https://aistudio.google.com/app/apikey
API_KEY = os.getenv("GEMINI_API_KEY") 
genai.configure(api_key=API_KEY)

# Using Flash because it's fast and cheap (free tier available)
model = genai.GenerativeModel('gemini-1.5-flash')

# 2. Database Setup
conn = sqlite3.connect('news.db')
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS news 
             (title TEXT, link TEXT UNIQUE, summary TEXT, date TEXT, tag TEXT)''')
conn.commit()

# 3. The Summarizer Function (Updated for Gemini)
def summarize_text(text):
    try:
        # Gemini handles large context well, but let's keep it focused
        prompt = (
            "You are an expert tech news editor. "
            "Summarize the following text into 3 clear bullet points. "
            "Focus strictly on AI updates, new tools, or major tech shifts. "
            f"\n\nTEXT TO SUMMARIZE:\n{text[:10000]}"
        )
        
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"Gemini Error: {e}")
        return "Error summarizing."

# 4. The Scraper
def run_scraper():
    # Load sources
    with open('websites.json', 'r') as f:
        sources = json.load(f)

    for source in sources:
        print(f"Checking {source['name']}...")
        
        try:
            # Method A: RSS Feed (Preferred)
            if source.get('rss_url'):
                feed = feedparser.parse(source['rss_url'])
                for entry in feed.entries[:3]: 
                    process_article(entry.link, source['tag'])
                    
            # Method B: Direct Scraping
            else:
                paper = newspaper.build(source['url'], memoize_articles=False)
                for article in paper.articles[:3]:
                    process_article(article.url, source['tag'])
        except Exception as e:
            print(f"Skipping source {source['name']} due to error: {e}")

def process_article(url, tag):
    # Check if exists
    c.execute("SELECT link FROM news WHERE link=?", (url,))
    if c.fetchone():
        return 

    try:
        article = newspaper.Article(url)
        article.download()
        article.parse()
        
        # Simple filter: Only process if it mentions 'AI', 'Artificial Intelligence', or 'LLM'
        # This saves API calls for irrelevant news
        keywords = ['ai', 'artificial intelligence', 'llm', 'gpt', 'machine learning', 'neural']
        if not any(k in article.text.lower() for k in keywords) and tag != "AI Papers":
            print(f"Skipping {article.title} (No AI keywords found)")
            return

        print(f"Summarizing: {article.title}")
        
        # Add a small delay to respect rate limits if on free tier
        time.sleep(2) 
        
        summary = summarize_text(article.text)
        
        c.execute("INSERT INTO news VALUES (?, ?, ?, ?, ?)", 
                  (article.title, url, summary, datetime.now(), tag))
        conn.commit()
        
    except Exception as e:
        print(f"Failed to process {url}: {e}")

if __name__ == "__main__":
    run_scraper()