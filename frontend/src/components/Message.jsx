import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

export default function Message({ message, isActive, onClick }) {
  const { userQuery, answer, sourceDocuments, isLoading, isError, timestamp } = message

  const timeStr = timestamp?.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

  return (
    <div
      className={`message-block${isActive ? ' active' : ''}`}
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={e => e.key === 'Enter' && onClick()}
    >
      {/* User query */}
      <div className="message-query">
        <span className="role-badge role-user">You</span>
        <p className="query-text">{userQuery}</p>
        <span className="message-time">{timeStr}</span>
      </div>

      {/* AI answer */}
      <div className="message-answer">
        <span className="role-badge role-ai">◈</span>

        {isLoading ? (
          <div className="loading-dots">
            <span className="dot" /><span className="dot" /><span className="dot" />
          </div>
        ) : (
          <div style={{ flex: 1, minWidth: 0 }}>
            {isError ? (
              <p className="answer-text error">{answer}</p>
            ) : (
              <div className="answer-markdown">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {answer}
                </ReactMarkdown>
              </div>
            )}

            {!isError && sourceDocuments?.length > 0 && (
              <div className="source-hint">
                <span>
                  {sourceDocuments.length} source{sourceDocuments.length !== 1 ? 's' : ''} cited
                </span>
                <span>→</span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
