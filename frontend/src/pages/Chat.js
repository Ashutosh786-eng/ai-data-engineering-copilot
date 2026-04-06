import React, { useState, useEffect, useRef } from 'react';
import { FiSend, FiPlus, FiMessageSquare, FiCpu } from 'react-icons/fi';
import ReactMarkdown from 'react-markdown';
import { createChatSession, listChatSessions, getChatMessages, sendChatMessage, listPipelines } from '../services/api';
import './Chat.css';

function Chat() {
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [pipelines, setPipelines] = useState([]);
  const [selectedPipeline, setSelectedPipeline] = useState('');
  const messagesEndRef = useRef(null);

  useEffect(() => {
    listChatSessions().then(r => setSessions(r.data)).catch(() => {});
    listPipelines().then(r => setPipelines(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (activeSession) {
      getChatMessages(activeSession.id)
        .then(r => setMessages(r.data))
        .catch(() => {});
    }
  }, [activeSession]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleNewSession = async () => {
    try {
      const res = await createChatSession({
        pipeline_id: selectedPipeline || null,
        title: selectedPipeline
          ? `Chat - ${pipelines.find(p => p.id === selectedPipeline)?.name || 'Pipeline'}`
          : 'New Chat',
      });
      setSessions(prev => [res.data, ...prev]);
      setActiveSession(res.data);
      setMessages([]);
    } catch {}
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || !activeSession || sending) return;

    const userMessage = { role: 'user', content: input, id: Date.now().toString(), created_at: new Date().toISOString() };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setSending(true);

    try {
      const res = await sendChatMessage(activeSession.id, { content: input });
      setMessages(prev => [...prev, res.data]);
    } catch {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, something went wrong. Please try again.',
        id: 'error',
        created_at: new Date().toISOString(),
      }]);
    }
    setSending(false);
  };

  return (
    <div className="chat-page">
      <div className="chat-sidebar">
        <div className="chat-sidebar-header">
          <h3>Chat Sessions</h3>
          <button className="btn btn-primary btn-sm" onClick={handleNewSession}>
            <FiPlus />
          </button>
        </div>

        <div className="pipeline-selector">
          <select
            value={selectedPipeline}
            onChange={e => setSelectedPipeline(e.target.value)}
            className="form-input"
          >
            <option value="">No pipeline context</option>
            {pipelines.map(p => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>

        <div className="session-list">
          {sessions.map(session => (
            <button
              key={session.id}
              className={`session-item ${activeSession?.id === session.id ? 'active' : ''}`}
              onClick={() => setActiveSession(session)}
            >
              <FiMessageSquare />
              <div className="session-info">
                <span className="session-title">{session.title}</span>
                <span className="session-date">
                  {new Date(session.created_at).toLocaleDateString()}
                </span>
              </div>
            </button>
          ))}
        </div>
      </div>

      <div className="chat-main">
        {!activeSession ? (
          <div className="chat-welcome">
            <FiCpu className="welcome-icon" />
            <h2>Data Engineering Copilot</h2>
            <p>Ask questions about your data pipelines, get optimization advice, or debug issues.</p>
            <div className="suggestions">
              {[
                'How can I optimize my pipeline for better performance?',
                'What are common issues with ADF copy activities?',
                'Explain the best practices for incremental loading',
                'How do I handle slowly changing dimensions in Synapse?',
              ].map(suggestion => (
                <button
                  key={suggestion}
                  className="suggestion-btn"
                  onClick={() => { setInput(suggestion); if (!activeSession) handleNewSession(); }}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            <div className="chat-messages">
              {messages.length === 0 && (
                <div className="chat-welcome" style={{ padding: '40px 0' }}>
                  <p>Start a conversation with the Copilot</p>
                </div>
              )}
              {messages.map(msg => (
                <div key={msg.id} className={`message ${msg.role}`}>
                  <div className="message-avatar">
                    {msg.role === 'user' ? 'U' : <FiCpu />}
                  </div>
                  <div className="message-content">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </div>
                </div>
              ))}
              {sending && (
                <div className="message assistant">
                  <div className="message-avatar"><FiCpu /></div>
                  <div className="message-content typing">
                    <span className="dot" /><span className="dot" /><span className="dot" />
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            <form className="chat-input-form" onSubmit={handleSend}>
              <input
                type="text"
                value={input}
                onChange={e => setInput(e.target.value)}
                placeholder="Ask about your pipeline..."
                className="chat-input"
                disabled={sending}
              />
              <button type="submit" className="btn btn-primary" disabled={sending || !input.trim()}>
                <FiSend />
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}

export default Chat;
