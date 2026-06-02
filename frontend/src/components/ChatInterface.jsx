import React, { useState, useEffect, useRef } from 'react';
import { Send, MapPin, Sparkles, MessageSquare, History, Plus, Trash2, Loader2 } from 'lucide-react';

export default function ChatInterface({ onItineraryUpdate, activeSessionId, setActiveSessionId }) {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [showHistory, setShowHistory] = useState(false);
  const chatEndRef = useRef(null);

  // Suggestions for quick-clicking
  const suggestions = [
    "Plan a 3-day safari in Hwange",
    "Hwange & Mana Pools wildlife expedition",
    "Show me a Victoria Falls & Zambezi package",
    "Explore rugged Gonarezhou Cliffs"
  ];

  // Helper to extract JSON block from markdown message
  const extractItinerary = (text) => {
    try {
      const jsonRegex = /```json\s*([\s\S]*?)\s*```/;
      const match = text.match(jsonRegex);
      if (match && match[1]) {
        return JSON.parse(match[1].trim());
      }
    } catch (e) {
      console.error("Failed to parse JSON itinerary payload:", e);
    }
    return null;
  };

  // Helper to strip out the JSON block so it doesn't display as raw text in chat
  const cleanMessageText = (text) => {
    return text.replace(/```json\s*[\s\S]*?\s*```/g, '').trim();
  };

  // Fetch all sessions on mount
  useEffect(() => {
    fetchSessions();
  }, []);

  // Fetch session history when activeSessionId changes
  useEffect(() => {
    if (activeSessionId) {
      fetchSessionHistory(activeSessionId);
    } else {
      // Start a fresh empty chat if no active session
      const newId = 'session_' + Math.random().toString(36).substr(2, 9);
      setActiveSessionId(newId);
      setMessages([{
        role: 'assistant',
        message: 'Mhoroi! (Hello!) I am your TourPlan AI travel guide. I can craft the perfect itinerary for your Zimbabwean safari. Where would you like to explore? Try Hwange, Mana Pools, Gonarezhou, or Victoria Falls!',
        timestamp: new Date().toISOString()
      }]);
      onItineraryUpdate(null);
    }
  }, [activeSessionId]);

  // Scroll to bottom of chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const fetchSessions = async () => {
    try {
      const res = await fetch('http://localhost:5000/api/sessions');
      if (res.ok) {
        const data = await res.json();
        setSessions(data);
      }
    } catch (err) {
      console.error("Error fetching sessions:", err);
    }
  };

  const fetchSessionHistory = async (sessId) => {
    try {
      setIsLoading(true);
      const res = await fetch(`http://localhost:5000/api/sessions/${sessId}`);
      if (res.ok) {
        const data = await res.json();
        if (data.length > 0) {
          setMessages(data);
          
          // Find the last assistant message with an itinerary
          let foundItinerary = null;
          for (let i = data.length - 1; i >= 0; i--) {
            if (data[i].role === 'assistant') {
              const itin = extractItinerary(data[i].message);
              if (itin) {
                foundItinerary = itin;
                break;
              }
            }
          }
          onItineraryUpdate(foundItinerary);
        } else {
          // Empty session
          setMessages([{
            role: 'assistant',
            message: 'Mhoroi! Let\'s plan your trip. Where in Zimbabwe are you headed?',
            timestamp: new Date().toISOString()
          }]);
          onItineraryUpdate(null);
        }
      }
    } catch (err) {
      console.error("Error fetching session history:", err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = async (textToSend) => {
    const text = textToSend || inputText.trim();
    if (!text || isLoading) return;

    if (!textToSend) setInputText('');

    // Append user message immediately to the UI
    const newUserMsg = {
      role: 'user',
      message: text,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, newUserMsg]);
    setIsLoading(true);

    try {
      const res = await fetch('http://localhost:5000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          sessionId: activeSessionId
        })
      });

      if (!res.ok) throw new Error("Server response error");

      const data = await res.json();
      
      // Append assistant message
      const newAssistantMsg = {
        role: 'assistant',
        message: data.response,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, newAssistantMsg]);

      // Check if response contains an itinerary JSON block
      const itinerary = extractItinerary(data.response);
      if (itinerary) {
        onItineraryUpdate(itinerary);
      }

      // Refresh sessions to show updated titles/sessions
      fetchSessions();
    } catch (err) {
      console.error("Error sending message:", err);
      setMessages(prev => [...prev, {
        role: 'assistant',
        message: "Pamusoroi (Apologies), I encountered an error communicating with the server. Please ensure the Flask backend is running on port 5000.",
        timestamp: new Date().toISOString()
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewSession = () => {
    setActiveSessionId(''); // triggers useEffect to generate new ID
    setShowHistory(false);
  };

  const handleDeleteSession = async (sessId, e) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this trip log?")) return;
    try {
      const res = await fetch(`http://localhost:5000/api/sessions/${sessId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        fetchSessions();
        if (activeSessionId === sessId) {
          handleNewSession();
        }
      }
    } catch (err) {
      console.error("Error deleting session:", err);
    }
  };

  return (
    <div className="flex flex-col h-full glass-panel rounded-xl overflow-hidden border border-slate-200/60 shadow-lg">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 bg-white/60 border-b border-slate-200/60">
        <div className="flex items-center gap-2">
          <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-ping"></div>
          <div>
            <span className="font-bold text-slate-800 text-sm tracking-wide">TourPlan Zimbabwe</span>
            <span className="text-[10px] text-slate-500 block -mt-0.5">Zimbabwe Expert Concierge</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* History Button */}
          <button 
            onClick={() => setShowHistory(!showHistory)}
            className={`p-2 rounded-lg transition-all ${
              showHistory 
                ? 'bg-safari-600 text-white' 
                : 'bg-slate-100 text-slate-600 hover:text-slate-900 hover:bg-slate-200 border border-slate-200/60'
            }`}
            title="Chat History"
          >
            <History className="w-4 h-4" />
          </button>
          
          {/* New Chat Button */}
          <button 
            onClick={handleNewSession}
            className="flex items-center gap-1 bg-safari-500 hover:bg-safari-600 text-white text-xs font-semibold px-3 py-2 rounded-lg transition-all shadow-md shadow-safari-500/20"
          >
            <Plus className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">New Plan</span>
          </button>
        </div>
      </div>

      {/* History Sidebar overlay */}
      {showHistory && (
        <div className="absolute inset-0 bg-white/95 backdrop-blur-md z-30 transition-all duration-300 flex flex-col p-4 border-r border-slate-200/80">
          <div className="flex items-center justify-between border-b border-slate-200/80 pb-3 mb-3">
            <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-safari-500" />
              Saved Trip Itineraries
            </h3>
            <button 
              onClick={() => setShowHistory(false)}
              className="text-xs text-slate-600 hover:text-slate-900 px-2.5 py-1 rounded bg-slate-100 border border-slate-200 hover:bg-slate-200 transition-all"
            >
              Close
            </button>
          </div>
          <div className="flex-1 overflow-y-auto space-y-2">
            {sessions.length === 0 ? (
              <div className="text-center py-8 text-xs text-slate-400">No saved sessions yet. Start a chat!</div>
            ) : (
              sessions.map(sess => (
                <div 
                  key={sess.sessionId}
                  onClick={() => {
                    setActiveSessionId(sess.sessionId);
                    setShowHistory(false);
                  }}
                  className={`p-3 rounded-lg border text-left cursor-pointer transition-all flex items-center justify-between ${
                    activeSessionId === sess.sessionId 
                      ? 'bg-safari-50 border-safari-300 shadow-sm' 
                      : 'bg-slate-50/50 border-slate-200/60 hover:border-slate-300 hover:bg-slate-100/50'
                  }`}
                >
                  <div className="truncate flex-1 pr-2">
                    <div className={`text-xs font-semibold truncate ${activeSessionId === sess.sessionId ? 'text-safari-900' : 'text-slate-800'}`}>{sess.title || "Safari Itinerary"}</div>
                    <div className="text-[9px] text-slate-400 mt-0.5">{new Date(sess.createdAt).toLocaleString()}</div>
                  </div>
                  <button 
                    onClick={(e) => handleDeleteSession(sess.sessionId, e)}
                    className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded transition-all"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Message History Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, index) => {
          const isUser = msg.role === 'user';
          const displayedText = isUser ? msg.message : cleanMessageText(msg.message);

          return (
            <div 
              key={index} 
              className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
            >
              <div 
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-xs leading-relaxed shadow-sm ${
                  isUser 
                    ? 'bg-safari-600 text-white rounded-br-none border border-safari-500 shadow-md shadow-safari-500/10' 
                    : 'bg-white text-slate-800 border border-slate-200/80 rounded-bl-none'
                }`}
              >
                {/* Format markdown simple bullets or bold text manually for clean look */}
                <div className="whitespace-pre-line space-y-1">
                  {displayedText}
                </div>
              </div>
            </div>
          );
        })}

        {/* Loading / Typing indicator */}
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-white border border-slate-200/80 rounded-2xl rounded-bl-none px-4 py-3 text-xs text-slate-500 flex items-center gap-2 shadow-sm">
              <Loader2 className="w-3.5 h-3.5 animate-spin text-safari-500" />
              <span>TourPlan AI is mapping your Zimbabwean route...</span>
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      {/* Suggestion Chips */}
      {messages.length <= 1 && !isLoading && (
        <div className="px-4 pb-2">
          <div className="text-[10px] text-slate-500 mb-1.5 font-bold uppercase tracking-wider">Suggested Exploration Trails:</div>
          <div className="flex flex-wrap gap-2">
            {suggestions.map((sug, idx) => (
              <button 
                key={idx}
                onClick={() => handleSendMessage(sug)}
                className="text-[10px] bg-slate-50 hover:bg-slate-100 text-safari-700 border border-slate-200 hover:border-safari-300 px-2.5 py-1.5 rounded-full transition-all text-left font-medium shadow-sm"
              >
                {sug}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Form Input */}
      <form 
        onSubmit={(e) => { e.preventDefault(); handleSendMessage(); }}
        className="p-3 bg-slate-50/50 border-t border-slate-200/60 flex gap-2"
      >
        <input 
          type="text" 
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder="Ask about Zimbabwean parks, activities, or planning..."
          className="flex-1 bg-white border border-slate-200 rounded-xl px-4 py-2.5 text-xs text-slate-800 focus:outline-none focus:border-safari-500 focus:ring-1 focus:ring-safari-500 transition-all placeholder-slate-400"
          disabled={isLoading}
        />
        <button 
          type="submit" 
          disabled={isLoading || !inputText.trim()}
          className="bg-safari-500 hover:bg-safari-600 disabled:opacity-50 disabled:hover:bg-safari-500 text-white p-2.5 rounded-xl transition-all shadow-md shadow-safari-500/10 flex items-center justify-center"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}
