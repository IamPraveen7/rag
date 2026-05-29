import { useState, useCallback, useEffect } from 'react'
import { useAuth } from './context/AuthContext'
import { apiFetch } from './api'
import AuthPage from './components/AuthPage'
import ApiKeyPrompt from './components/ApiKeyPrompt'
import ChatPanel from './components/ChatPanel'
import DocumentPanel from './components/DocumentPanel'
import InputBar from './components/InputBar'
import ThemeToggle from './components/ThemeToggle'

export default function App() {
  const { token, user, logout } = useAuth()

  const [messages,      setMessages]      = useState([])
  const [activeId,      setActiveId]      = useState(null)
  const [isLoading,     setIsLoading]     = useState(false)
  const [documents,     setDocuments]     = useState([])
  const [docsReady,     setDocsReady]     = useState(false)
  const [showKeyPrompt, setShowKeyPrompt] = useState(false)

  useEffect(() => {
    if (!token || !user?.has_api_key) return
    apiFetch('/api/documents', {}, token)
      .then(r => r.json())
      .then(data => {
        const docs = data.documents ?? []
        setDocuments(docs)
        setDocsReady(docs.length > 0)
      })
      .catch(() => {})
  }, [token, user?.has_api_key])

  const handleUploaded = useCallback((newDocs) => {
    setDocuments(newDocs)
    setDocsReady(newDocs.length > 0)
  }, [])

  const handleDeleted = useCallback((updatedDocs) => {
    setDocuments(updatedDocs)
    setDocsReady(updatedDocs.length > 0)
  }, [])

  const sendQuery = useCallback(async (query) => {
    if (!query.trim() || isLoading || !docsReady) return

    const id = Date.now()
    setMessages(prev => [...prev, {
      id,
      userQuery: query,
      answer: null,
      sourceDocuments: [],
      vectorSearchQuery: null,
      isLoading: true,
      isError: false,
      timestamp: new Date(),
    }])
    setActiveId(id)
    setIsLoading(true)

    try {
      const res = await apiFetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      }, token)

      if (res.status === 401 || res.status === 429) {
        const err = await res.json().catch(() => ({ detail: res.statusText }))
        setMessages(prev => prev.map(m =>
          m.id !== id ? m : { ...m, answer: err.detail, isLoading: false, isError: true }
        ))
        setShowKeyPrompt(true)
        return
      }

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(err.detail ?? res.statusText)
      }

      const data = await res.json()
      setMessages(prev => prev.map(m =>
        m.id !== id ? m : {
          ...m,
          answer: data.answer,
          sourceDocuments: data.source_documents,
          vectorSearchQuery: data.vector_search_query,
          isLoading: false,
        }
      ))
    } catch (err) {
      setMessages(prev => prev.map(m =>
        m.id !== id ? m : { ...m, answer: `Error: ${err.message}`, isLoading: false, isError: true }
      ))
    } finally {
      setIsLoading(false)
    }
  }, [isLoading, docsReady, token])

  const active = messages.find(m => m.id === activeId)

  if (!token) return <AuthPage />
  if (!user?.has_api_key) return <ApiKeyPrompt />

  return (
    <div className="app-layout">
      <header className="app-header">
        <div className="header-brand">
          <span className="brand-icon">◈</span>
          <h1 className="brand-name">Research Intelligence</h1>
        </div>
        <div className="header-right">
          {docsReady && (
            <span className="doc-count-badge">
              {documents.length} doc{documents.length !== 1 ? 's' : ''} loaded
            </span>
          )}
          <span className="user-badge">{user?.username}</span>
          <button
            className="apikey-update-btn"
            onClick={() => setShowKeyPrompt(true)}
            title="Update Groq API Key"
          >
            🔑 API Key
          </button>
          <ThemeToggle />
          <button className="logout-btn" onClick={logout}>Sign out</button>
          <span className="header-badge">RAG · PDF · Groq</span>
        </div>
      </header>

      {showKeyPrompt && (
        <ApiKeyPrompt onDismiss={() => setShowKeyPrompt(false)} />
      )}

      <div className="app-body">
        <section className="chat-section">
          <ChatPanel
            messages={messages}
            activeId={activeId}
            onSelect={setActiveId}
            docsReady={docsReady}
          />
          <InputBar
            onSubmit={sendQuery}
            isLoading={isLoading}
            disabled={!docsReady}
            placeholder={
              docsReady
                ? 'Ask a question about your documents…  (Enter to send)'
                : 'Upload documents first to start chatting…'
            }
          />
        </section>

        <aside className="sources-section">
          <DocumentPanel
            documents={documents}
            sources={active?.sourceDocuments ?? []}
            vectorSearchQuery={active?.vectorSearchQuery}
            onUploaded={handleUploaded}
            onDeleted={handleDeleted}
            token={token}
          />
        </aside>
      </div>
    </div>
  )
}
