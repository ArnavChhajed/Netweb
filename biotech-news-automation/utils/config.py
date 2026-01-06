import os
from dotenv import load_dotenv

def load_config():
    """Load configuration from environment variables"""
    load_dotenv()
    
    config = {
        'openai_api_key': os.getenv('OPENAI_API_KEY'),
        'max_articles_default': int(os.getenv('MAX_ARTICLES', '5')),
        'debug': os.getenv('DEBUG', 'False').lower() == 'true'
    }
    
    return config