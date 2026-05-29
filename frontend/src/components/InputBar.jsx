import { useState, useRef, useCallback } from 'react'

export default function InputBar({ onSubmit, isLoading, disabled = false, placeholder }) {
  const [value, setValue] = useState('')
  const textareaRef       = useRef(null)

  const handleSubmit = useCallback(() => {
    const q = value.trim()
    if (!q || isLoading || disabled) return
    onSubmit(q)
    setValue('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
    textareaRef.current?.focus()
  }, [value, isLoading, disabled, onSubmit])

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit() }
  }

  const handleChange = (e) => {
    setValue(e.target.value)
    const el = e.target
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 140)}px`
  }

  const hasValue  = value.trim().length > 0
  const isDisabled = isLoading || disabled

  return (
    <div className="input-bar">
      <textarea
        ref={textareaRef}
        className="input-textarea"
        value={value}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        placeholder={placeholder ?? 'Ask a question about your documents…'}
        rows={1}
        disabled={isDisabled}
      />
      <button
        className={`send-btn${isLoading ? ' spinning' : ''}${hasValue && !isDisabled ? ' ready' : ''}`}
        onClick={handleSubmit}
        disabled={isDisabled || !hasValue}
        title="Send"
      >
        {isLoading ? '◌' : '→'}
      </button>
    </div>
  )
}
