A multi-agent workflow automation system that fetches, summarizes, and communicates biotech news for enterprise use.

## Features

- **Agent 1 (News Fetcher)**: Fetches latest biotech news from Google News and arXiv
- **Agent 2 (Summarizer)**: Creates executive-friendly bullet point summaries using OpenAI GPT
- **Agent 3 (Communicator)**: Generates professional email drafts
- **Interactive UI**: Clean Streamlit interface for easy use

## Setup Instructions

### 1. Prerequisites
- Python 3.8 or higher
- OpenAI API key

### 2. Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd biotech-news-automation

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

1. Copy `.env.template` to `.env`
2. Add your OpenAI API key to the `.env` file:
```
OPENAI_API_KEY=your_actual_api_key_here
```

### 4. Running the Application

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

## Usage

1. Enter your OpenAI API key in the sidebar
2. Type a biotech topic (e.g., "CRISPR gene editing", "cancer research")
3. Click "Fetch & Process News"
4. View the fetched articles, summaries, and generated email
5. Download the email draft as .txt or .md file

## Project Structure

```
biotech-news-automation/
├── app.py                 # Main Streamlit application
├── agents/
│   ├── __init__.py
│   ├── news_fetcher.py    # Agent 1: News fetching
│   ├── summarizer.py      # Agent 2: Article summarization  
│   └── communicator.py    # Agent 3: Email generation
├── utils/
│   ├── __init__.py
│   └── config.py          # Configuration management
├── requirements.txt       # Python dependencies
├── .env                  # Environment variables
└── README.md             # This file
```

## Customization

- Modify `max_articles` in the sidebar to fetch more/fewer articles
- Edit the prompts in `summarizer.py` and `communicator.py` to adjust output style
- Add new news sources by extending the `NewsFetcher` class

## Troubleshooting

- **API Key Error**: Make sure your OpenAI API key is valid and has credits
- **No Articles Found**: Try different keywords or check your internet connection  
- **Slow Performance**: Reduce the number of max articles in the sidebar

## License