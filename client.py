"""
Geeta-GPT API Client
Python client library for interacting with the Geeta-GPT API
"""

import requests
from typing import Optional, List, Dict
import json


class GeetaGPTClient:
    """Client for Geeta-GPT API"""
    
    def __init__(self, base_url: str = "http://localhost:8000", api_key: Optional[str] = None):
        """
        Initialize client
        
        Args:
            base_url: Base URL of the API
            api_key: Optional API key for authentication
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.session_id: Optional[str] = None
        self.session = requests.Session()
        
        if api_key:
            self.session.headers.update({"Authorization": f"Bearer {api_key}"})
    
    def ask(
        self,
        question: str,
        include_sources: bool = True,
        max_sources: int = 3,
        use_session: bool = True
    ) -> Dict:
        """
        Ask a question
        
        Args:
            question: Your question about the Bhagavad Gita
            include_sources: Include source passages in response
            max_sources: Maximum number of sources to return
            use_session: Use session for conversation tracking
        
        Returns:
            Response dictionary with answer and metadata
        """
        # Create session if needed
        if use_session and not self.session_id:
            self.create_session()
        
        payload = {
            "question": question,
            "include_sources": include_sources,
            "max_sources": max_sources
        }
        
        if use_session and self.session_id:
            payload["session_id"] = self.session_id
        
        response = self.session.post(
            f"{self.base_url}/ask",
            json=payload
        )
        response.raise_for_status()
        return response.json()
    
    def ask_stream(self, question: str):
        """
        Ask a question with streaming response
        
        Yields:
            Chunks of the response as they arrive
        """
        payload = {
            "question": question,
            "include_sources": False
        }
        
        if self.session_id:
            payload["session_id"] = self.session_id
        
        response = self.session.post(
            f"{self.base_url}/ask/stream",
            json=payload,
            stream=True
        )
        response.raise_for_status()
        
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                if line.startswith('data: '):
                    data = json.loads(line[6:])
                    yield data
    
    def create_session(self) -> str:
        """Create a new conversation session"""
        response = self.session.get(f"{self.base_url}/session/new")
        response.raise_for_status()
        
        data = response.json()
        self.session_id = data["session_id"]
        return self.session_id
    
    def get_history(self, session_id: Optional[str] = None) -> Dict:
        """Get conversation history"""
        sid = session_id or self.session_id
        
        if not sid:
            raise ValueError("No session ID provided")
        
        response = self.session.get(f"{self.base_url}/history/{sid}")
        response.raise_for_status()
        return response.json()
    
    def clear_history(self, session_id: Optional[str] = None) -> Dict:
        """Clear conversation history"""
        sid = session_id or self.session_id
        
        if not sid:
            raise ValueError("No session ID provided")
        
        response = self.session.delete(f"{self.base_url}/history/{sid}")
        response.raise_for_status()
        return response.json()
    
    def health(self) -> Dict:
        """Check API health"""
        response = self.session.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()
    
    def stats(self) -> Dict:
        """Get API statistics"""
        response = self.session.get(f"{self.base_url}/stats")
        response.raise_for_status()
        return response.json()
    
    def wait_until_ready(self, timeout: int = 300, check_interval: int = 5):
        """
        Wait until the API is ready
        
        Args:
            timeout: Maximum time to wait in seconds
            check_interval: Time between health checks
        """
        import time
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                health = self.health()
                if health["model_loaded"]:
                    return True
            except:
                pass
            
            time.sleep(check_interval)
        
        raise TimeoutError("API did not become ready in time")


# =============================
#  CONVENIENCE FUNCTIONS
# =============================

def quick_ask(question: str, base_url: str = "http://localhost:8000") -> str:
    """
    Quick one-off question (no session)
    
    Args:
        question: Your question
        base_url: API base URL
    
    Returns:
        Answer string
    """
    client = GeetaGPTClient(base_url)
    response = client.ask(question, use_session=False)
    return response["answer"]


# =============================
#  EXAMPLE USAGE
# =============================

if __name__ == "__main__":
    # Example 1: Simple question
    print("Example 1: Simple Question")
    print("="*60)
    
    client = GeetaGPTClient()
    
    # Check if API is ready
    health = client.health()
    print(f"API Status: {health['status']}")
    
    if not health['model_loaded']:
        print("Waiting for model to load...")
        client.wait_until_ready()
    
    # Ask a question
    response = client.ask("What is dharma?")
    print(f"\nQuestion: {response['question']}")
    print(f"Answer: {response['answer']}")
    print(f"Processing time: {response['processing_time']}s")
    
    if response.get('sources'):
        print(f"\nSources: {len(response['sources'])} passages")
    
    print("\n" + "="*60 + "\n")
    
    # Example 2: Conversation with history
    print("Example 2: Conversation")
    print("="*60)
    
    questions = [
        "What does Krishna teach about karma yoga?",
        "How is this different from bhakti yoga?",
        "Which path should I follow?"
    ]
    
    for i, q in enumerate(questions, 1):
        print(f"\nQ{i}: {q}")
        response = client.ask(q, include_sources=False)
        print(f"A{i}: {response['answer'][:200]}...")
    
    # View history
    history = client.get_history()
    print(f"\nTotal questions in session: {history['total_questions']}")
    
    print("\n" + "="*60 + "\n")
    
    # Example 3: Streaming response
    print("Example 3: Streaming Response")
    print("="*60)
    
    print("\nQ: What is the ultimate message of the Bhagavad Gita?")
    print("A: ", end="", flush=True)
    
    for chunk in client.ask_stream("What is the ultimate message of the Bhagavad Gita?"):
        if 'chunk' in chunk:
            print(chunk['chunk'], end=" ", flush=True)
        elif 'status' in chunk and chunk['status'] == 'complete':
            print("\n")
    
    print("="*60 + "\n")
    
    # Example 4: Quick ask
    print("Example 4: Quick Ask (no session)")
    print("="*60)
    
    answer = quick_ask("What are the three gunas?")
    print(f"Answer: {answer[:200]}...")
    
    print("\n" + "="*60)