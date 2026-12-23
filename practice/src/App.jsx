import { useEffect, useRef, useState } from 'react'

const icons = {
  orbit: <><circle cx="12" cy="12" r="4.5" /><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-35 12 12)" /><circle cx="19.5" cy="6.5" r="1" fill="currentColor" stroke="none" /></>,
  spark: <><path d="M12 2.8 14.5 9.5 21.2 12 14.5 14.5 12 21.2 9.5 14.5 2.8 12 9.5 9.5Z" /><path d="M19 3v4M17 5h4" /></>,
  arrow: <path d="M12 19V5m-6 6 6-6 6 6" />,
  alert: <><circle cx="12" cy="12" r="9" /><path d="M12 7.5v5m0 3.8h.01" /></>,
}

function Icon({ name, size = 20 }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">
      {icons[name]}
    </svg>
  )
}

// The server streams one JSON event per line.
async function askAgent(message, history, onEvent) {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history }),
  }).catch(() => {
    throw new Error('Could not reach the server. Check that it is running and try again.')
  })

  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body?.error || 'The server could not answer. Please try again.')
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += value
    const lines = buffer.split('\n')
    buffer = lines.pop()
    for (const line of lines) {
      if (line) onEvent(JSON.parse(line))
    }
  }
}

function Welcome() {
  return (
    <div className="welcome">
      <section className="hero" aria-labelledby="welcome-title">
        <div className="hero-copy">
          <div className="hero-label"><Icon name="spark" size={15} /> Your AI assistant</div>
          <h1 id="welcome-title">What are we<br /><em>exploring today?</em></h1>
          <p>Write, learn, or work through an idea with Orbit.</p>
        </div>
      </section>
    </div>
  )
}

function Conversation({ messages, waiting }) {
  const writing = messages.at(-1)?.role === 'agent'

  return (
    <div className="conversation" role="log" aria-label="Conversation">
      {messages.map((message, index) => message.role === 'tool' ? (
        <div className="message-tool" key={index}>{message.text}</div>
      ) : (
        <article className={`message message-${message.role}`} key={index}>
          {message.role !== 'user' && (
            <span className="message-avatar"><Icon name={message.role === 'error' ? 'alert' : 'orbit'} size={19} /></span>
          )}
          <div className="message-content">
            <h2>{message.role === 'user' ? 'You' : 'Orbit'}</h2>
            <p>{message.text}</p>
          </div>
        </article>
      ))}
      {waiting && !writing && (
        <div className="message message-agent" role="status">
          <span className="message-avatar"><Icon name="orbit" size={19} /></span>
          <div className="message-content">
            <h2>Orbit</h2>
            <p className="thinking">Thinking<span className="thinking-dots" aria-hidden="true"><i /><i /><i /></span></p>
          </div>
        </div>
      )}
    </div>
  )
}

function Composer({ draft, onChange, onSubmit, waiting, inputRef }) {
  return (
    <div className="composer-area">
      <form className="composer" onSubmit={onSubmit}>
        <textarea
          ref={inputRef}
          aria-label="Message Orbit"
          placeholder="Message Orbit…"
          enterKeyHint="send"
          rows={1}
          value={draft}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault()
              event.currentTarget.form.requestSubmit()
            }
          }}
        />
        <div className="composer-actions">
          <button className="send-button" type="submit" aria-label="Send message"
            disabled={waiting || !draft.trim()}>
            <Icon name="arrow" size={20} />
          </button>
        </div>
      </form>
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [draft, setDraft] = useState('')
  const [waiting, setWaiting] = useState(false)
  const inputRef = useRef(null)
  const scrollRef = useRef(null)

  useEffect(() => {
    const viewport = scrollRef.current
    viewport.scrollTop = messages.length ? viewport.scrollHeight : 0
  }, [messages, waiting])

  useEffect(() => {
    const textarea = inputRef.current
    textarea.style.height = 'auto'
    textarea.style.height = `${Math.min(textarea.scrollHeight, 148)}px`
  }, [draft])

  function addMessage(role, text) {
    setMessages((current) => [...current, { role, text }])
  }

  function addText(text) {
    setMessages((current) => {
      const last = current.at(-1)
      if (last?.role !== 'agent') return [...current, { role: 'agent', text }]
      return [...current.slice(0, -1), { ...last, text: last.text + text }]
    })
  }

  function handleEvent(event) {
    if (event.type === 'token') addText(event.text)
    if (event.type === 'tool_start') addMessage('tool', `Using ${event.name}`)
    if (event.type === 'error') addMessage('error', event.error)
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const message = draft.trim()
    if (!message || waiting) return

    // Only what was said goes in the history: not tool lines or errors.
    const history = messages
      .filter((m) => m.role === 'user' || m.role === 'agent')
      .map(({ role, text }) => ({ role, text }))

    addMessage('user', message)
    setDraft('')
    setWaiting(true)

    try {
      await askAgent(message, history, handleEvent)
    } catch (error) {
      addMessage('error', error.message)
    } finally {
      setWaiting(false)
    }
  }

  return (
    <main className="workspace">
      <header className="workspace-bar">
        <div className="brand">
          <span className="brand-mark"><Icon name="orbit" size={22} /></span>
          <span>orbit<span className="brand-period">.</span></span>
        </div>
        <span className="model"><Icon name="spark" size={15} /> Gemini Flash Lite</span>
      </header>
      <div className="workspace-scroll" ref={scrollRef}>
        {messages.length > 0 ? <Conversation messages={messages} waiting={waiting} /> : <Welcome />}
      </div>
      <Composer draft={draft} onChange={setDraft} onSubmit={handleSubmit} waiting={waiting} inputRef={inputRef} />
    </main>
  )
}
