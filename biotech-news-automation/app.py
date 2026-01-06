import streamlit as st
import os
from datetime import datetime
from agents.news_fetcher import NewsFetcher
from agents.summarizer import Summarizer  
from agents.communicator import Communicator
from utils.config import load_config

# Load configuration
config = load_config()

def main():
    st.set_page_config(
        page_title="Biotech News Automation",
        page_icon="🧬",
        layout="wide"
    )
    
    st.title("🧬 Biotech News Automation System")
    st.markdown("*Enterprise-grade biotech news reporting automation*")
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input("OpenAI API Key", type="password", 
                               value=os.getenv("OPENAI_API_KEY", ""))
        max_articles = st.slider("Max Articles", 3, 10, 5)
        
    if not api_key:
        st.error("Please enter your OpenAI API Key in the sidebar")
        return
    
    # Main interface
    topic = st.text_input("Enter biotech topic/keyword:", 
                         placeholder="e.g., CRISPR gene editing, cancer research")
    
    col1, col2 = st.columns([1, 1])
    with col1:
        fetch_button = st.button("🔄 Fetch & Process News", type="primary")
    with col2:
        refresh_button = st.button("↻ Refresh")
    
    if fetch_button or refresh_button:
        if not topic:
            st.error("Please enter a topic")
            return
            
        process_news(topic, api_key, max_articles)

def process_news(topic, api_key, max_articles):
    """Process news through the multi-agent pipeline"""
    
    # Initialize agents
    news_fetcher = NewsFetcher()
    summarizer = Summarizer(api_key)
    communicator = Communicator(api_key)
    
    # Progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Stage 1: Fetch News
        status_text.text("🔍 Agent 1: Fetching latest biotech news...")
        progress_bar.progress(25)
        
        articles = news_fetcher.fetch_news(topic, max_articles)
        
        if not articles:
            st.error("No articles found for this topic")
            return
            
        # Stage 2: Summarize Articles
        status_text.text("📝 Agent 2: Summarizing articles...")
        progress_bar.progress(50)
        
        summaries = summarizer.summarize_articles(articles)
        
        # Stage 3: Generate Communication
        status_text.text("✉️ Agent 3: Generating email draft...")
        progress_bar.progress(75)
        
        email_draft = communicator.generate_email(topic, summaries)
        
        progress_bar.progress(100)
        status_text.text("✅ Processing complete!")
        
        # Display results
        display_results(articles, summaries, email_draft, topic)
        
    except Exception as e:
        st.error(f"Error processing news: {str(e)}")

def display_results(articles, summaries, email_draft, topic):
    """Display the results in organized sections"""
    
    st.success("Processing completed successfully!")
    
    # Articles Section
    st.header("📰 Fetched Articles")
    for i, article in enumerate(articles, 1):
        with st.expander(f"Article {i}: {article['title'][:100]}..."):
            st.write(f"**Source:** {article['source']}")
            st.write(f"**Date:** {article['date']}")
            st.write(f"**URL:** [Read Full Article]({article['url']})")
            if article.get('description'):
                st.write(f"**Description:** {article['description']}")
    
    # Summaries Section  
    st.header("📋 Executive Summaries")
    for i, summary in enumerate(summaries, 1):
        st.subheader(f"Summary {i}")
        for bullet in summary['bullets']:
            st.write(f"• {bullet}")
        st.write("---")
    
    # Email Draft Section
    st.header("✉️ Email Draft")
    st.text_area("Generated Email:", email_draft, height=300)
    
    # Download buttons
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            label="📥 Download Email (.txt)",
            data=email_draft,
            file_name=f"biotech_news_{topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.txt",
            mime="text/plain"
        )
    
    with col2:
        md_content = f"# Biotech News Report: {topic}\n\n{email_draft}"
        st.download_button(
            label="📥 Download Email (.md)",
            data=md_content,
            file_name=f"biotech_news_{topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown"
        )

if __name__ == "__main__":
    main()