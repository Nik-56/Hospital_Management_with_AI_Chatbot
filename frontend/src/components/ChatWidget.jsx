import React, { useState } from 'react';
import { MessageCircle, X, Send, Bot } from 'lucide-react';
import api from '../api/axios';

const ChatWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    { text: "Hi! Ask me anything about doctors, appointments, or your history.", sender: "bot" }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMsg = input.trim();
    setMessages((prev) => [...prev, { text: userMsg, sender: "user" }]);
    setInput("");
    setLoading(true);

    try {
      const res = await api.post('/chat/', { query: userMsg });
      
      // Ensure the response is always a string so React doesn't crash if an object is returned
      const botReply = typeof res.data.response === 'string' 
        ? res.data.response 
        : JSON.stringify(res.data.response);
        
      setMessages((prev) => [...prev, { text: botReply, sender: "bot" }]);
    } catch (err) {
      setMessages((prev) => [...prev, { text: "I'm having trouble connecting right now. Please try again later.", sender: "bot" }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {/* Floating Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 right-6 bg-brand-600 hover:bg-brand-500 text-white p-4 rounded-full shadow-lg transition-transform hover:scale-105 z-50 flex items-center justify-center glow-effect"
        style={{ boxShadow: '0 0 20px rgba(99, 102, 241, 0.4)' }}
      >
        {isOpen ? <X className="h-6 w-6" /> : <MessageCircle className="h-6 w-6" />}
      </button>

      {/* Chat Window */}
      {isOpen && (
        <div className="fixed bottom-24 right-6 w-80 sm:w-96 min-h-[400px] max-h-[600px] bg-slate-900 border border-slate-700/50 rounded-2xl shadow-2xl z-50 flex flex-col overflow-hidden glass-panel">
          
          {/* Header */}
          <div className="bg-slate-800/80 p-4 border-b border-slate-700 flex items-center">
            <div className="bg-brand-500/20 p-2 rounded-full mr-3">
              <Bot className="text-brand-400 h-5 w-5" />
            </div>
            <div>
              <h3 className="text-slate-200 font-semibold text-sm">Hospital Assistant</h3>
              <p className="text-xs text-brand-400">Powered by AI</p>
            </div>
          </div>

          {/* Messages Area */}
          <div className="flex-1 p-4 overflow-y-auto space-y-4 bg-slate-900/50">
            {messages.map((msg, index) => (
              <div key={index} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div 
                  className={`max-w-[80%] p-3 rounded-2xl text-sm leading-relaxed ${
                    msg.sender === 'user' 
                      ? 'bg-brand-600 text-white rounded-br-sm'
                      : 'bg-slate-800 text-slate-200 border border-slate-700 rounded-bl-sm'
                  }`}
                >
                  {msg.text}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="bg-slate-800 border border-slate-700 text-slate-400 p-3 rounded-2xl rounded-bl-sm flex space-x-2">
                  <span className="w-2 h-2 rounded-full bg-slate-500 animate-bounce"></span>
                  <span className="w-2 h-2 rounded-full bg-slate-500 animate-bounce delay-75"></span>
                  <span className="w-2 h-2 rounded-full bg-slate-500 animate-bounce delay-150"></span>
                </div>
              </div>
            )}
          </div>

          {/* Input Area */}
          <div className="p-3 bg-slate-800/80 border-t border-slate-700">
            <form onSubmit={sendMessage} className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Type your question..."
                className="flex-1 bg-slate-900 border border-slate-600 text-slate-200 rounded-full px-4 py-2 text-sm focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500 transition-colors placeholder:text-slate-500"
              />
              <button 
                type="submit"
                disabled={!input.trim() || loading}
                className="bg-brand-600 hover:bg-brand-500 disabled:opacity-50 disabled:cursor-not-allowed text-white p-2 rounded-full transition-colors flex items-center justify-center pointer-events-auto"
              >
                <Send className="h-4 w-4" />
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
};

export default ChatWidget;
