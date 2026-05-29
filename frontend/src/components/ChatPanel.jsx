import { useEffect, useRef } from 'react'
import Message from './Message'

export default function ChatPanel({ messages, activeId, onSelect, docsReady }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="chat-panel">
      {messages.length === 0 && (
        <div className="chat-empty">
          <div className="empty-icon">{docsReady ? '◈' : '▤'}</div>
          {docsReady ? (
            <>
              <p className="empty-title">Ready to answer questions</p>
              <p className="empty-sub">
                Your documents are indexed. Ask anything and sources will appear on the right.
              </p>
            </>
          ) : (
            <>
              <p className="empty-title">No documents loaded</p>
              <p className="empty-sub">
                Upload one or more PDFs using the panel on the right to get started.
              </p>
            </>
          )}
        </div>
      )}

      {messages.map(msg => (
        <Message
          key={msg.id}
          message={msg}
          isActive={msg.id === activeId}
          onClick={() => onSelect(msg.id)}
        />
      ))}

      <div ref={bottomRef} />
    </div>
  )
}
