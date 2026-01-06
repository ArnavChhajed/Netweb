from openai import OpenAI
from typing import List, Dict

class Summarizer:
    """Agent 2: Summarizes articles into executive-friendly bullet points"""
    
    def __init__(self, api_key: str):
        self.client = OpenAI(api_key=api_key)
    
    def summarize_articles(self, articles: List[Dict]) -> List[Dict]:
        """Summarize each article into bullet points"""
        summaries = []
        
        for article in articles:
            summary = self._summarize_single_article(article)
            summaries.append(summary)
        
        return summaries
    
    def _summarize_single_article(self, article: Dict) -> Dict:
        """Summarize a single article"""
        try:
            # Combine title and description for context
            content = f"Title: {article['title']}\n\nDescription: {article.get('description', 'No description available')}"
            
            prompt = f"""
            Summarize the following biotech news article into 2-3 concise bullet points suitable for executives:
            
            {content}
            
            Requirements:
            - Each bullet point should be one clear, actionable insight
            - Focus on business implications and key developments
            - Keep each bullet under 25 words
            - Use professional, executive-friendly language
            
            Format as bullet points starting with •
            """
            
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.3
            )
            
            summary_text = response.choices[0].message.content.strip()
            
            # Parse bullet points
            bullets = [
                line.strip().lstrip('•').strip() 
                for line in summary_text.split('\n') 
                if line.strip() and ('•' in line or line.strip().startswith('-'))
            ]
            
            return {
                'title': article['title'],
                'bullets': bullets,
                'source': article['source'],
                'url': article['url']
            }
            
        except Exception as e:
            print(f"Error summarizing article: {e}")
            return {
                'title': article['title'],
                'bullets': [f"Summary unavailable: {str(e)}"],
                'source': article['source'],
                'url': article['url']
            }
