"""
Utility functions for Geeta-GPT
"""

import re
from typing import List, Dict, Tuple
from pathlib import Path
import json

# =============================
#  TEXT PROCESSING
# =============================

def extract_verse_reference(text: str) -> List[str]:
    """
    Extract chapter and verse references from text
    Examples: "Chapter 2, Verse 47", "2.47", "BG 2.47"
    """
    patterns = [
        r'Chapter\s+(\d+),?\s+Verse\s+(\d+)',
        r'(\d+)\.(\d+)',
        r'BG\s+(\d+)\.(\d+)',
        r'Bhagavad\s+Gita\s+(\d+):(\d+)'
    ]
    
    references = []
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            chapter, verse = match.groups()
            references.append(f"{chapter}.{verse}")
    
    return list(set(references))  # Remove duplicates


def highlight_sanskrit_terms(text: str, terms_dict: Dict[str, str] = None) -> str:
    """
    Highlight and annotate Sanskrit terms
    """
    if terms_dict is None:
        # Common Sanskrit terms from Bhagavad Gita
        terms_dict = {
            'dharma': 'righteousness/duty',
            'karma': 'action',
            'yoga': 'union/discipline',
            'bhakti': 'devotion',
            'jnana': 'knowledge',
            'atman': 'soul/self',
            'brahman': 'ultimate reality',
            'moksha': 'liberation',
            'samsara': 'cycle of rebirth',
            'arjuna': 'the warrior prince',
            'krishna': 'Lord Krishna',
        }
    
    annotated_text = text
    for term, meaning in terms_dict.items():
        pattern = re.compile(r'\b' + re.escape(term) + r'\b', re.IGNORECASE)
        if pattern.search(annotated_text):
            # Add annotation (only first occurrence)
            annotated_text = pattern.sub(
                f"{term} ({meaning})", 
                annotated_text, 
                count=1
            )
    
    return annotated_text


def clean_model_output(text: str) -> str:
    """
    Clean up common issues in model-generated text
    """
    # Remove repeated phrases
    lines = text.split('\n')
    seen = set()
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        if line and line not in seen:
            cleaned_lines.append(line)
            seen.add(line)
    
    text = '\n'.join(cleaned_lines)
    
    # Remove excessive whitespace
    text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
    text = re.sub(r' +', ' ', text)
    
    # Remove incomplete sentences at the end
    if text and not text[-1] in '.!?"':
        sentences = text.split('.')
        if len(sentences) > 1:
            text = '.'.join(sentences[:-1]) + '.'
    
    return text.strip()


def truncate_context(context: str, max_length: int = 2000) -> str:
    """
    Intelligently truncate context to fit model limits
    """
    if len(context) <= max_length:
        return context
    
    # Try to break at sentence boundaries
    truncated = context[:max_length]
    last_period = truncated.rfind('.')
    
    if last_period > max_length * 0.8:  # If we can preserve 80%+
        return truncated[:last_period + 1]
    
    return truncated + "..."


# =============================
#  EVALUATION & METRICS
# =============================

def calculate_relevance_score(question: str, answer: str, context: str) -> float:
    """
    Simple relevance scoring based on keyword overlap
    """
    question_words = set(question.lower().split())
    answer_words = set(answer.lower().split())
    context_words = set(context.lower().split())
    
    # Remove common words
    stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'what', 'how', 'why'}
    question_words -= stop_words
    
    if not question_words:
        return 0.5
    
    # Calculate overlap
    answer_overlap = len(question_words & answer_words) / len(question_words)
    context_overlap = len(question_words & context_words) / len(question_words)
    
    # Combined score
    score = (answer_overlap * 0.6) + (context_overlap * 0.4)
    
    return min(score, 1.0)


def evaluate_answer_quality(answer: str) -> Dict[str, any]:
    """
    Evaluate answer quality with multiple metrics
    """
    metrics = {
        'length': len(answer),
        'word_count': len(answer.split()),
        'sentence_count': len([s for s in answer.split('.') if s.strip()]),
        'has_verse_reference': bool(extract_verse_reference(answer)),
        'completeness_score': 0.0
    }
    
    # Simple completeness heuristic
    if metrics['word_count'] < 20:
        metrics['completeness_score'] = 0.3
    elif metrics['word_count'] < 50:
        metrics['completeness_score'] = 0.6
    elif metrics['word_count'] < 100:
        metrics['completeness_score'] = 0.8
    else:
        metrics['completeness_score'] = 1.0
    
    # Bonus for citations
    if metrics['has_verse_reference']:
        metrics['completeness_score'] = min(metrics['completeness_score'] + 0.1, 1.0)
    
    return metrics


# =============================
#  DATA EXPORT
# =============================

def export_conversation_to_json(conversation_history: List[Dict], filepath: str):
    """
    Export conversation history to JSON
    """
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(conversation_history, f, indent=2, ensure_ascii=False)


def export_conversation_to_markdown(conversation_history: List[Dict], filepath: str):
    """
    Export conversation to readable Markdown
    """
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("# Geeta-GPT Conversation History\n\n")
        
        for i, exchange in enumerate(conversation_history, 1):
            f.write(f"## Question {i}\n\n")
            f.write(f"**Asked:** {exchange['timestamp']}\n\n")
            f.write(f"{exchange['question']}\n\n")
            f.write(f"### Answer\n\n")
            f.write(f"{exchange['answer']}\n\n")
            f.write("---\n\n")


# =============================
#  VERSE LOOKUP
# =============================

class VerseIndex:
    """
    Index for quick verse lookup
    """
    
    def __init__(self, csv_path: str):
        import pandas as pd
        self.df = pd.read_csv(csv_path)
        self._build_index()
    
    def _build_index(self):
        """Build verse lookup index"""
        self.index = {}
        
        if 'chapter' in self.df.columns and 'verse' in self.df.columns:
            for _, row in self.df.iterrows():
                key = f"{row['chapter']}.{row['verse']}"
                self.index[key] = {
                    'sanskrit': row.get('sanskrit', ''),
                    'transliteration': row.get('transliteration', ''),
                    'meaning': row.get('meaning', '')
                }
    
    def lookup(self, reference: str) -> Dict:
        """
        Lookup verse by reference (e.g., "2.47")
        """
        return self.index.get(reference, None)
    
    def get_chapter_summary(self, chapter: int) -> List[Dict]:
        """
        Get all verses from a chapter
        """
        chapter_verses = []
        for key, value in self.index.items():
            if key.startswith(f"{chapter}."):
                chapter_verses.append({
                    'reference': key,
                    **value
                })
        return sorted(chapter_verses, key=lambda x: x['reference'])


# =============================
#  PROMPT TEMPLATES
# =============================

ADVANCED_PROMPTS = {
    'philosophical': """You are a philosopher deeply versed in the Bhagavad Gita. 

Context: {context}

Question: {question}

Provide a philosophical analysis that:
1. Explains the core teaching
2. Connects to broader Vedantic philosophy
3. Relates to contemporary ethical questions

Answer:""",
    
    'practical': """You are a practical spiritual teacher explaining the Bhagavad Gita.

Context: {context}

Question: {question}

Provide practical guidance that:
1. Explains the teaching simply
2. Gives a modern example or application
3. Suggests how to practice this wisdom

Answer:""",
    
    'comparative': """You are a scholar of comparative religion and philosophy.

Context: {context}

Question: {question}

Provide an answer that:
1. Explains the Gita's teaching
2. Notes similarities/differences with other traditions if relevant
3. Highlights what makes this teaching unique

Answer:"""
}


def get_prompt_template(style: str = 'default') -> str:
    """
    Get prompt template by style
    """
    return ADVANCED_PROMPTS.get(style, ADVANCED_PROMPTS['practical'])


# =============================
#  TESTING UTILITIES
# =============================

def create_test_questions() -> List[str]:
    """
    Common test questions for evaluating the system
    """
    return [
        "What is dharma?",
        "What does Krishna teach about karma yoga?",
        "How should one face difficult duties according to the Gita?",
        "What is the relationship between action and detachment?",
        "Explain the concept of the Atman.",
        "What does the Gita say about controlling the mind?",
        "What are the three gunas?",
        "How does bhakti yoga differ from jnana yoga?",
        "What does Krishna reveal in his universal form?",
        "What is the ultimate message of the Bhagavad Gita?"
    ]


def run_evaluation_suite(geeta_gpt_instance, test_questions: List[str] = None) -> Dict:
    """
    Run evaluation on test questions
    """
    if test_questions is None:
        test_questions = create_test_questions()
    
    results = []
    
    print("\n" + "="*70)
    print("RUNNING EVALUATION SUITE")
    print("="*70)
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n[{i}/{len(test_questions)}] {question}")
        
        answer, sources = geeta_gpt_instance.answer_question(question)
        
        metrics = evaluate_answer_quality(answer)
        metrics['question'] = question
        metrics['answer'] = answer
        metrics['num_sources'] = len(sources)
        
        results.append(metrics)
        
        print(f"  → Quality score: {metrics['completeness_score']:.2f}")
        print(f"  → Word count: {metrics['word_count']}")
    
    # Summary statistics
    avg_score = sum(r['completeness_score'] for r in results) / len(results)
    avg_words = sum(r['word_count'] for r in results) / len(results)
    
    summary = {
        'average_quality_score': avg_score,
        'average_word_count': avg_words,
        'total_questions': len(results),
        'detailed_results': results
    }
    
    print("\n" + "="*70)
    print("EVALUATION SUMMARY")
    print("="*70)
    print(f"Average Quality Score: {avg_score:.2f}")
    print(f"Average Word Count: {avg_words:.0f}")
    
    return summary