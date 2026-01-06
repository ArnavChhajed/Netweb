import requests
import feedparser
from datetime import datetime, timedelta
from typing import List, Dict
import time

class NewsFetcher:
    """Agent 1: Fetches biotech news from multiple sources"""
    
    def __init__(self):
        self.sources = {
            'google_news': 'https://news.google.com/rss/search?q={}&hl=en-US&gl=US&ceid=US:en',
            'pubmed': 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi',
            'arxiv': 'http://export.arxiv.org/api/query'
        }
    
    def fetch_news(self, topic: str, max_articles: int = 5) -> List[Dict]:
        """Fetch news from multiple sources"""
        all_articles = []
        
        # Fetch from Google News RSS
        google_articles = self._fetch_google_news(topic, max_articles // 2)
        all_articles.extend(google_articles)
        
        # Fetch from arXiv (for research papers)
        arxiv_articles = self._fetch_arxiv(topic, max_articles // 2)
        all_articles.extend(arxiv_articles)
        
        # Sort by date and return top articles
        all_articles.sort(key=lambda x: x['date'], reverse=True)
        return all_articles[:max_articles]
    
    def _fetch_google_news(self, topic: str, max_articles: int) -> List[Dict]:
        """Fetch from Google News RSS"""
        try:
            # Add biotech-related terms to improve relevance
            enhanced_query = f"{topic} biotech OR biotechnology OR pharmaceutical"
            url = self.sources['google_news'].format(enhanced_query)
            
            feed = feedparser.parse(url)
            articles = []
            
            for entry in feed.entries[:max_articles]:
                article = {
                    'title': entry.title,
                    'url': entry.link,
                    'description': getattr(entry, 'summary', ''),
                    'date': self._parse_date(getattr(entry, 'published', '')),
                    'source': 'Google News'
                }
                articles.append(article)
            
            return articles
            
        except Exception as e:
            print(f"Error fetching Google News: {e}")
            return []
    
    def _fetch_arxiv(self, topic: str, max_articles: int) -> List[Dict]:
        """Fetch from arXiv API"""
        try:
            # Construct arXiv query for biotech topics
            query = f"all:{topic} AND (cat:q-bio* OR cat:physics.bio-ph)"
            params = {
                'search_query': query,
                'start': 0,
                'max_results': max_articles,
                'sortBy': 'submittedDate',
                'sortOrder': 'descending'
            }
            
            response = requests.get(self.sources['arxiv'], params=params)
            
            if response.status_code == 200:
                feed = feedparser.parse(response.text)
                articles = []
                
                for entry in feed.entries:
                    article = {
                        'title': entry.title,
                        'url': entry.link,
                        'description': entry.summary[:300] + "..." if len(entry.summary) > 300 else entry.summary,
                        'date': self._parse_date(entry.published),
                        'source': 'arXiv'
                    }
                    articles.append(article)
                
                return articles
            
        except Exception as e:
            print(f"Error fetching arXiv: {e}")
            
        return []
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse date string to datetime object"""
        try:
            # Handle different date formats
            formats = [
                '%a, %d %b %Y %H:%M:%S %Z',
                '%Y-%m-%dT%H:%M:%SZ',
                '%Y-%m-%d',
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
                    
            # If no format works, return current time
            return datetime.now()
            
        except:
            return datetime.now()