import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader2, BookOpen, Sparkles, Flame, Star, History, Trash2, RefreshCw } from 'lucide-react';

export default function GeetaGPT() {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [apiStatus, setApiStatus] = useState('checking');
  const [isInitializing, setIsInitializing] = useState(true);
  const [sessionId, setSessionId] = useState(null);
  const [showHistory, setShowHistory] = useState(false);
  const messagesEndRef = useRef(null);

  const API_URL = 'http://localhost:8000';

  useEffect(() => {
    initializeApp();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const initializeApp = async () => {
    await checkApiHealth();
    await createSession();
    setTimeout(() => setIsInitializing(false), 2000);
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const checkApiHealth = async () => {
    try {
      const response = await fetch(`${API_URL}/health`);
      const data = await response.json();
      setApiStatus(data.status === 'healthy' ? 'ready' : 'initializing');
    } catch (error) {
      setApiStatus('offline');
    }
  };

  const createSession = async () => {
    try {
      const response = await fetch(`${API_URL}/session/new`);
      const data = await response.json();
      setSessionId(data.session_id);
    } catch (error) {
      console.error('Failed to create session:', error);
    }
  };

  const handleSubmit = async () => {
    if (!question.trim() || loading) return;

    const userQuestion = question.trim();
    setQuestion('');
    
    // Reset textarea height
    const textarea = document.querySelector('textarea');
    if (textarea) textarea.style.height = '60px';
    
    setMessages(prev => [...prev, { type: 'user', content: userQuestion }]);
    setLoading(true);

    try {
      console.log('Sending request to API...', { question: userQuestion, sessionId });
      
      const response = await fetch(`${API_URL}/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
          question: userQuestion,
          session_id: sessionId,
          include_sources: true,
          max_sources: 3
        }),
      });

      console.log('Response status:', response.status);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
        throw new Error(errorData.detail || `Server error: ${response.status}`);
      }

      const data = await response.json();
      console.log('Response data:', data);
      
      setMessages(prev => [...prev, {
        type: 'bot',
        content: data.answer,
        sources: data.sources,
        metrics: data.metrics,
        timestamp: data.timestamp,
        processingTime: data.processing_time
      }]);
    } catch (error) {
      console.error('API Error:', error);
      setMessages(prev => [...prev, {
        type: 'error',
        content: error.message || 'Failed to connect to the server. Please ensure the API is running on http://localhost:8000'
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      handleSubmit();
    }
  };

  const clearConversation = async () => {
    if (window.confirm('Clear entire conversation?')) {
      setMessages([]);
      if (sessionId) {
        try {
          await fetch(`${API_URL}/history/${sessionId}`, { method: 'DELETE' });
          await createSession();
        } catch (error) {
          console.error('Failed to clear history:', error);
        }
      }
    }
  };

  const sampleQuestions = [
    "What does the Gita say about karma?",
    "How to overcome fear according to the Bhagavad Gita?",
    "What is the path to self-realization?",
    "What does Krishna teach about duty?"
  ];

  if (isInitializing) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-950 via-purple-900 to-orange-900 flex items-center justify-center relative overflow-hidden">
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute top-20 left-20 w-72 h-72 bg-orange-500/20 rounded-full blur-3xl animate-pulse"></div>
          <div className="absolute bottom-20 right-20 w-96 h-96 bg-purple-500/20 rounded-full blur-3xl animate-pulse delay-700"></div>
          <div className="absolute top-1/2 left-1/2 w-64 h-64 bg-yellow-500/10 rounded-full blur-3xl animate-pulse delay-1000"></div>
        </div>

        <div className="relative z-10 text-center">
          <div className="relative mb-8">
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="w-32 h-32 border-4 border-orange-500/30 rounded-full animate-spin"></div>
            </div>
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="w-24 h-24 border-4 border-yellow-500/50 rounded-full animate-spin" style={{animationDirection: 'reverse', animationDuration: '3s'}}></div>
            </div>
            <div className="relative bg-gradient-to-br from-orange-500 via-amber-500 to-yellow-500 w-20 h-20 rounded-full flex items-center justify-center mx-auto shadow-2xl shadow-orange-500/50 animate-pulse">
              <BookOpen className="w-10 h-10 text-white" />
            </div>
          </div>
          
          <h1 className="text-5xl font-bold mb-4 bg-gradient-to-r from-orange-300 via-amber-200 to-yellow-300 bg-clip-text text-transparent animate-pulse">
            Geeta-GPT
          </h1>
          <p className="text-orange-200/80 text-lg mb-6">Awakening Ancient Wisdom...</p>
          
          <div className="flex items-center justify-center gap-2">
            <div className="w-2 h-2 bg-orange-400 rounded-full animate-bounce"></div>
            <div className="w-2 h-2 bg-amber-400 rounded-full animate-bounce delay-100"></div>
            <div className="w-2 h-2 bg-yellow-400 rounded-full animate-bounce delay-200"></div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 relative overflow-hidden">
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-orange-500/10 rounded-full blur-3xl animate-pulse"></div>
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-purple-500/10 rounded-full blur-3xl animate-pulse delay-700"></div>
        <div className="absolute top-1/2 left-1/2 w-64 h-64 bg-yellow-500/5 rounded-full blur-3xl animate-pulse delay-1000"></div>
        
        {[...Array(20)].map((_, i) => (
          <div
            key={i}
            className="absolute w-1 h-1 bg-orange-400/30 rounded-full"
            style={{
              top: `${Math.random() * 100}%`,
              left: `${Math.random() * 100}%`,
              animation: `float ${5 + Math.random() * 10}s ease-in-out infinite`,
              animationDelay: `${Math.random() * 5}s`
            }}
          />
        ))}
      </div>

      <style>{`
        @keyframes float {
          0%, 100% { transform: translateY(0) translateX(0); opacity: 0; }
          50% { transform: translateY(-100px) translateX(50px); opacity: 1; }
        }
        .delay-100 { animation-delay: 0.1s; }
        .delay-200 { animation-delay: 0.2s; }
        .delay-700 { animation-delay: 0.7s; }
        .delay-1000 { animation-delay: 1s; }
      `}</style>

      <header className="bg-black/40 backdrop-blur-xl border-b border-orange-500/20 sticky top-0 z-10 shadow-lg shadow-purple-900/20">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <div className="flex items-center gap-3">
            <div className="relative">
              <div className="absolute inset-0 bg-gradient-to-br from-orange-500 to-amber-600 rounded-xl blur-lg opacity-50 animate-pulse"></div>
              <div className="relative bg-gradient-to-br from-orange-500 to-amber-600 p-2 rounded-xl">
                <BookOpen className="w-6 h-6 text-white" />
              </div>
            </div>
            <div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-orange-400 via-amber-300 to-yellow-400 bg-clip-text text-transparent">
                Geeta-GPT
              </h1>
              <p className="text-sm text-orange-200/60">Divine Wisdom Unveiled</p>
            </div>
            <div className="ml-auto flex items-center gap-2">
              {messages.length > 0 && (
                <>
                  <button
                    onClick={() => checkApiHealth()}
                    className="p-2 hover:bg-orange-500/10 rounded-lg transition-colors"
                    title="Refresh connection"
                  >
                    <RefreshCw className="w-4 h-4 text-orange-400" />
                  </button>
                  <button
                    onClick={clearConversation}
                    className="p-2 hover:bg-red-500/10 rounded-lg transition-colors"
                    title="Clear conversation"
                  >
                    <Trash2 className="w-4 h-4 text-red-400" />
                  </button>
                </>
              )}
              <Star className="w-4 h-4 text-orange-400 animate-pulse" />
              <div className={`px-3 py-1 rounded-full text-xs font-medium backdrop-blur-sm border ${
                apiStatus === 'ready' 
                  ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' 
                  : apiStatus === 'initializing' 
                  ? 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30 animate-pulse' 
                  : 'bg-red-500/20 text-red-300 border-red-500/30'
              }`}>
                {apiStatus === 'ready' ? '● Connected' :
                 apiStatus === 'initializing' ? '● Awakening...' :
                 '● Dormant'}
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-6 pb-32 relative z-10">
        {messages.length === 0 ? (
          <div className="text-center py-12 animate-fade-in">
            <div className="relative mb-8 inline-block">
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-32 h-32 border-2 border-orange-500/30 rounded-full animate-ping"></div>
              </div>
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-28 h-28 border-2 border-yellow-500/20 rounded-full animate-pulse"></div>
              </div>
              
              <div className="relative bg-gradient-to-br from-orange-500 via-amber-500 to-yellow-600 w-24 h-24 rounded-2xl flex items-center justify-center shadow-2xl shadow-orange-500/50 animate-float">
                <Sparkles className="w-12 h-12 text-white animate-pulse" />
              </div>
            </div>
            
            <h2 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-orange-300 via-amber-200 to-yellow-300 mb-3 animate-pulse">
              Seek the Eternal Truth
            </h2>
            <p className="text-purple-200/70 mb-2 text-lg">
              Ask and receive wisdom from the sacred Bhagavad Gita
            </p>
            <div className="flex items-center justify-center gap-2 mb-8">
              <Flame className="w-4 h-4 text-orange-400 animate-pulse" />
              <span className="text-orange-300/50 text-sm">Divine knowledge awaits</span>
              <Flame className="w-4 h-4 text-orange-400 animate-pulse" />
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-w-2xl mx-auto">
              {sampleQuestions.map((q, i) => (
                <button
                  key={i}
                  onClick={() => setQuestion(q)}
                  className="group relative p-5 bg-gradient-to-br from-purple-900/50 to-slate-900/50 rounded-xl border border-orange-500/20 hover:border-orange-400/50 backdrop-blur-sm transition-all duration-300 text-left overflow-hidden hover:shadow-lg hover:shadow-orange-500/20 hover:scale-105"
                >
                  <div className="absolute inset-0 bg-gradient-to-br from-orange-500/0 to-amber-500/0 group-hover:from-orange-500/10 group-hover:to-amber-500/10 transition-all duration-300"></div>
                  <p className="relative text-sm text-purple-200/80 group-hover:text-orange-200 transition-colors">
                    {q}
                  </p>
                  <Sparkles className="absolute bottom-2 right-2 w-4 h-4 text-orange-400/0 group-hover:text-orange-400/50 transition-all" />
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'} animate-slide-in`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-6 py-4 backdrop-blur-sm ${
                    msg.type === 'user'
                      ? 'bg-gradient-to-br from-orange-600/90 to-amber-600/90 text-white shadow-lg shadow-orange-500/30 border border-orange-400/30'
                      : msg.type === 'error'
                      ? 'bg-red-900/50 border border-red-500/30 text-red-200'
                      : 'bg-purple-900/30 border border-orange-500/20 text-purple-100 shadow-lg shadow-purple-900/20'
                  }`}
                >
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                  
                  {msg.processingTime && (
                    <div className="mt-2 text-xs text-orange-300/50">
                      ⚡ {msg.processingTime}s
                    </div>
                  )}
                  
                  {msg.sources && msg.sources.length > 0 && (
                    <details className="mt-4 pt-4 border-t border-orange-500/20">
                      <summary className="text-sm text-orange-300 cursor-pointer hover:text-orange-200 font-medium flex items-center gap-2">
                        <BookOpen className="w-4 h-4" />
                        Sacred Passages Referenced ({msg.sources.length})
                      </summary>
                      <div className="mt-3 space-y-2">
                        {msg.sources.map((source, i) => (
                          <div key={i} className="text-sm text-purple-200/70 bg-black/30 p-3 rounded-lg border border-orange-500/10">
                            <div className="flex items-center justify-between mb-1">
                              <span className="font-semibold text-orange-300 flex items-center gap-1">
                                <Star className="w-3 h-3" />
                                Passage {i + 1}
                              </span>
                              {source.metadata?.chapter && source.metadata?.verse && (
                                <span className="text-xs text-orange-400/60">
                                  Ch. {source.metadata.chapter}, V. {source.metadata.verse}
                                </span>
                              )}
                            </div>
                            <p className="mt-1">{source.content.substring(0, 250)}...</p>
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              </div>
            ))}
            
            {loading && (
              <div className="flex justify-start animate-slide-in">
                <div className="bg-purple-900/30 border border-orange-500/20 rounded-2xl px-6 py-4 backdrop-blur-sm shadow-lg shadow-purple-900/20">
                  <div className="flex items-center gap-3 text-purple-200">
                    <div className="relative">
                      <Loader2 className="w-5 h-5 animate-spin text-orange-400" />
                      <div className="absolute inset-0 w-5 h-5 border-2 border-orange-400/30 rounded-full animate-ping"></div>
                    </div>
                    <span>Channeling divine wisdom...</span>
                    <Sparkles className="w-4 h-4 text-yellow-400 animate-pulse" />
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>
        )}
      </main>

      <div className="fixed bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 via-purple-900/40 to-transparent pb-6 pt-12 backdrop-blur-sm">
        <div className="max-w-4xl mx-auto px-4">
          <div className="relative">
            <div className="absolute inset-0 bg-gradient-to-r from-orange-500/20 to-purple-500/20 rounded-2xl blur-xl"></div>
            <div className="relative bg-black/60 rounded-2xl shadow-2xl border border-orange-500/30 overflow-hidden backdrop-blur-xl">
              <div className="flex items-end gap-2 p-2">
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={handleKeyPress}
                  placeholder="Type your question about the Bhagavad Gita..."
                  className="flex-1 border-0 bg-transparent text-purple-100 placeholder-purple-400/50 focus:ring-0 focus:outline-none px-4 py-4 h-[60px]"
                  disabled={loading || apiStatus !== 'ready'}
                  autoComplete="off"
                />
                <button
                  onClick={handleSubmit}
                  disabled={!question.trim() || loading || apiStatus !== 'ready'}
                  className="relative group bg-gradient-to-br from-orange-500 to-amber-600 text-white p-3 rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-lg hover:shadow-orange-500/50 hover:scale-105 h-[60px] w-[60px] flex items-center justify-center"
                >
                  <div className="absolute inset-0 bg-gradient-to-br from-orange-400 to-yellow-500 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity blur-sm"></div>
                  {loading ? (
                    <Loader2 className="relative w-5 h-5 animate-spin" />
                  ) : (
                    <Send className="relative w-5 h-5" />
                  )}
                </button>
              </div>
            </div>
          </div>
          {apiStatus !== 'ready' && (
            <p className="text-center text-sm text-orange-300/60 mt-3 flex items-center justify-center gap-2">
              {apiStatus === 'initializing' ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Awakening the oracle...
                </>
              ) : (
                <>
                  <Star className="w-4 h-4" />
                  The oracle sleeps - start the API server
                </>
              )}
            </p>
          )}
          <p className="text-center text-xs text-purple-400/40 mt-2">
            Type your own question or click a sample above
          </p>
        </div>
      </div>

      <style>{`
        @keyframes float {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-20px); }
        }
        .animate-float {
          animation: float 3s ease-in-out infinite;
        }
        @keyframes slide-in {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        .animate-slide-in {
          animation: slide-in 0.5s ease-out;
        }
        @keyframes fade-in {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        .animate-fade-in {
          animation: fade-in 1s ease-out;
        }
      `}</style>
    </div>
  );
}