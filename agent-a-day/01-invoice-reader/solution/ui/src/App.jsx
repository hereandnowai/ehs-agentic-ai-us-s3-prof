import { useEffect, useRef, useState } from 'react'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const ACCEPT = '.pdf,.png,.jpg,.jpeg,.heic,.heif,.xlsx'
const SUGGESTIONS = [
  'Put these invoices into a new spreadsheet',
  'Add these invoices to my AP log',
  'Which invoices need review, and why?',
  "What's the total we owe in USD?",
]

// A plain-English line for each tool call.
function describe(step) {
  const a = step.args || {}
  switch (step.tool) {
    case 'list_files': return 'Looked at the available files'
    case 'read_invoice': return `Read ${a.filename}`
    case 'get_columns': return `Looked up the columns of ${a.workbook}`
    case 'read_sheet': return `Read ${a.workbook}`
    case 'find_duplicate': return `Checked ${a.workbook} for invoice ${a.invoice_number}`
    case 'sum_column': return `Added up ${a.column}${a.where_column ? ` where ${a.where_column} is ${a.equals}` : ''}`
    case 'create_spreadsheet': return `Created ${a.name}`
    case 'add_row': return `Wrote a row to ${a.workbook}`
    case 'update_cell': return `Changed ${a.column} in row ${a.row}`
    case 'delete_row': return `Deleted row ${a.row}`
    case 'flag_for_review': return `Flagged ${a.filename} for review`
    default: return step.tool
  }
}

// One rubber stamp per invoice handled in this turn, worked out from the steps.
function stamps(steps) {
  const out = []
  for (const s of steps.filter((x) => x.tool === 'read_invoice' && x.result)) {
    let number = null
    try { number = JSON.parse(s.result).invoice.invoice_number } catch { continue }
    const file = s.args.filename
    const added = steps.find((x) => x.tool === 'add_row' && x.result?.startsWith('Added') &&
      Object.values(x.args.values || {}).some((v) => String(v) === number || String(v) === file))
    const flag = steps.find((x) => x.tool === 'flag_for_review' && x.args.filename === file)
    const row = added?.result.match(/row (\d+)/)?.[1]
    if (added && flag) out.push({ file, text: 'NEEDS REVIEW', tone: 'amber', note: `Row ${row}: ${flag.args.reason}` })
    else if (added) out.push({ file, text: 'ENTERED', tone: 'green', note: `Row ${row}` })
    else if (flag) out.push({ file, text: /duplicate/i.test(flag.args.reason) ? 'DUPLICATE' : 'NOT ENTERED', tone: 'red', note: flag.args.reason })
  }
  return out
}

// Tiny formatter for the agent's replies: paragraphs, bullet lists and **bold**.
function Formatted({ text }) {
  const bold = (line) => line.split(/(\*\*[^*]+\*\*)/g).map((p, i) =>
    p.startsWith('**') ? <strong key={i}>{p.slice(2, -2)}</strong> : p)
  const blocks = []
  for (const line of text.split('\n')) {
    const item = line.match(/^\s*(?:[-*•]|\d+[.)])\s+(.*)/)
    if (item) {
      const last = blocks[blocks.length - 1]
      if (last?.type === 'list') last.items.push(item[1])
      else blocks.push({ type: 'list', items: [item[1]] })
    } else if (line.trim()) blocks.push({ type: 'p', text: line })
  }
  return blocks.map((b, i) => b.type === 'list'
    ? <ul key={i}>{b.items.map((t, j) => <li key={j}>{bold(t)}</li>)}</ul>
    : <p key={i}>{bold(b.text)}</p>)
}

function Thumb({ item }) {
  const isSheet = item.name.toLowerCase().endsWith('.xlsx')
  const src = item.sample ? `${API}/preview/${encodeURIComponent(item.name)}` : item.url
  return (
    <span className="thumb">
      {isSheet ? <span className="tile sheet">XLSX</span>
        : src ? <img src={src} alt="" />
          : <span className="tile">{item.name.split('.').pop().toUpperCase()}</span>}
      <span className="thumb-name">{item.name}</span>
    </span>
  )
}

function Steps({ steps, working }) {
  const [open, setOpen] = useState(false)
  if (!steps.length) return working ? <p className="working">Thinking…</p> : null
  const show = open || working
  return (
    <div className="steps-box">
      <button className="steps-toggle" onClick={() => setOpen(!open)} aria-expanded={show} disabled={working}>
        {working ? `Working: ${steps.length} step${steps.length > 1 ? 's' : ''} so far` : `${show ? 'Hide' : 'Show'} the ${steps.length} steps it took`}
      </button>
      {show && (
        <ol className="steps">
          {steps.map((s) => (
            <li key={s.id} className={`${s.kind} ${s.result === undefined ? 'pending' : ''}`}>
              <span className="step-name">{describe(s)}</span>
              {s.tool === 'add_row' && s.args.values ? (
                <dl className="mapping">
                  {Object.entries(s.args.values).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{String(v)}</dd></div>)}
                </dl>
              ) : s.result && s.tool !== 'read_invoice' && s.tool !== 'read_sheet' && (
                <span className="step-result">{s.result.length > 160 ? s.result.slice(0, 160) + '…' : s.result}</span>
              )}
              {s.result?.startsWith('REFUSED') && <span className="refused">Blocked by the tool</span>}
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

function AgentMessage({ msg }) {
  const marks = stamps(msg.steps)
  return (
    <div className="msg agent">
      <span className="who">Invoice Assistant</span>
      <Steps steps={msg.steps} working={msg.working} />
      {marks.length > 0 && (
        <div className="stamps">
          {marks.map((m) => (
            <div key={m.file} className="stamp-card">
              <img src={`${API}/preview/${encodeURIComponent(m.file)}`} alt="" />
              <div className={`stamp ${m.tone}`}><span>{m.text}</span></div>
              <div className="stamp-caption"><b>{m.file}</b><span>{m.note}</span></div>
            </div>
          ))}
        </div>
      )}
      {msg.text && <div className="reply"><Formatted text={msg.text} /></div>}
      {msg.error && <div className="msg-error" role="alert">{msg.error}</div>}
    </div>
  )
}

export default function App() {
  const [thread, setThread] = useState(() => crypto.randomUUID())
  const [messages, setMessages] = useState([])
  const [draft, setDraft] = useState('')
  const [attached, setAttached] = useState([])
  const [samples, setSamples] = useState([])
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [workbook, setWorkbook] = useState(null)
  const [sheet, setSheet] = useState({ columns: [], rows: [], agent_rows: [], review: [] })
  const [offline, setOffline] = useState(false)
  const picker = useRef(null)
  const bottom = useRef(null)

  useEffect(() => {
    fetch(`${API}/samples`).then((r) => r.json()).then(setSamples).catch(() => setOffline(true))
  }, [])
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [messages])

  const loadSheet = (wb) => wb && fetch(`${API}/sheet/${encodeURIComponent(wb)}`).then((r) => r.json()).then(setSheet).catch(() => {})

  function addFiles(files) {
    const items = [...files].map((f) => ({
      name: f.name, file: f, url: /\.(png|jpe?g|webp)$/i.test(f.name) ? URL.createObjectURL(f) : null,
    }))
    setAttached((prev) => [...prev.filter((p) => !items.some((i) => i.name === p.name)), ...items])
  }
  const addSamples = (names) =>
    setAttached((prev) => [...prev.filter((p) => !names.includes(p.name)), ...names.map((name) => ({ name, sample: true }))])

  // Update the agent's message (always the last one) as events stream in.
  const patchLast = (fn) => setMessages((prev) => [...prev.slice(0, -1), fn(prev[prev.length - 1])])

  async function send(text) {
    const message = (text ?? draft).trim()
    if (busy || (!message && !attached.length)) return
    const form = new FormData()
    form.append('thread_id', thread)
    form.append('message', message)
    for (const a of attached) a.sample ? form.append('samples', a.name) : form.append('files', a.file)
    setMessages((prev) => [...prev,
      { role: 'user', text: message, files: attached },
      { role: 'agent', steps: [], text: '', working: true }])
    setDraft('')
    setAttached([])
    setBusy(true)
    try {
      const res = await fetch(`${API}/chat`, { method: 'POST', body: form })
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `HTTP ${res.status}`)
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      for (;;) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop()
        for (const line of lines.filter(Boolean)) {
          const ev = JSON.parse(line)
          if (ev.type === 'call') {
            patchLast((m) => ({ ...m, steps: [...m.steps, { ...ev }] }))
            if (ev.args.workbook) setWorkbook(ev.args.workbook)
          } else if (ev.type === 'result') {
            patchLast((m) => ({ ...m, steps: m.steps.map((s) => (s.id === ev.id ? { ...s, result: ev.result } : s)) }))
          } else if (ev.type === 'reply') {
            patchLast((m) => ({ ...m, text: ev.text }))
          } else if (ev.type === 'error') {
            patchLast((m) => ({ ...m, error: ev.text }))
          } else if (ev.type === 'done' && ev.workbook) {
            setWorkbook(ev.workbook)
            loadSheet(ev.workbook)
          }
        }
      }
      setOffline(false)
    } catch (e) {
      const offlineNow = e instanceof TypeError
      setOffline(offlineNow)
      patchLast((m) => ({ ...m, error: offlineNow ? "Can't reach the agent at localhost:8000. Start it with ./run.sh." : String(e.message) }))
    }
    patchLast((m) => ({ ...m, working: false }))
    setBusy(false)
  }

  // Refresh the spreadsheet whenever the agent writes to it.
  const lastAgent = messages[messages.length - 1]
  const writes = lastAgent?.steps?.filter((s) => ['add_row', 'update_cell', 'delete_row', 'create_spreadsheet'].includes(s.tool) && s.result).length || 0
  useEffect(() => { loadSheet(workbook) }, [writes, workbook])

  async function startOver() {
    await fetch(`${API}/reset`, { method: 'POST' }).catch(() => {})
    setThread(crypto.randomUUID())
    setMessages([])
    setAttached([])
    setWorkbook(null)
    setSheet({ columns: [], rows: [], agent_rows: [], review: [] })
  }

  const statusCol = sheet.columns.findIndex((c) => /status/i.test(c))
  const AMOUNT = /amount|total|tax|net|gross|subtotal|shipping/i
  const money = (v) => (v === '' || isNaN(Number(v)) ? v
    : Number(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }))

  return (
    <div className="app">
      <svg width="0" height="0" aria-hidden="true" style={{ position: 'absolute' }}>
        <filter id="ink">
          <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="3" />
          <feDisplacementMap in="SourceGraphic" scale="2.5" />
        </filter>
      </svg>
      <header className="topbar">
        <div>
          <h1>Invoice Assistant</h1>
          <p>Chat with an agent that turns invoices in any format into spreadsheet rows. You approve.</p>
        </div>
        <button className="quiet" onClick={startOver} disabled={busy}>Start over</button>
      </header>
      {offline && <div className="banner" role="alert">Can't reach the agent at localhost:8000. Start it with ./run.sh.</div>}

      <main className="layout">
        <section
          className={`chat ${dragging ? 'over' : ''}`} aria-label="Chat"
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false) }}
          onDrop={(e) => { e.preventDefault(); setDragging(false); addFiles(e.dataTransfer.files) }}>
          <div className="messages">
            {messages.length === 0 && (
              <div className="welcome">
                <p className="welcome-lead">
                  Attach invoices in any format (PDFs, scans, phone photos, iPhone HEIC) and tell me where they should go.
                  I'll write them into a spreadsheet, check the maths, catch duplicates, and flag anything a person should look at.
                </p>
                <div className="quick">
                  <button className="secondary" onClick={() => addSamples(samples.map((s) => s.name))} disabled={!samples.length}>
                    Attach the {samples.length} sample invoices
                  </button>
                  <button className="secondary" onClick={() => addSamples(['AP_Invoice_Log.xlsx'])}>Attach the sample AP log</button>
                </div>
              </div>
            )}
            {messages.map((m, i) => m.role === 'user' ? (
              <div key={i} className="msg user">
                {m.files.length > 0 && <div className="thumbs">{m.files.map((f) => <Thumb key={f.name} item={f} />)}</div>}
                {m.text && <p>{m.text}</p>}
              </div>
            ) : <AgentMessage key={i} msg={m} />)}
            <div ref={bottom} />
          </div>

          <div className="composer">
            {messages.length === 0 && (
              <div className="suggestions">
                {SUGGESTIONS.map((s) => <button key={s} className="chip" onClick={() => setDraft(s)}>{s}</button>)}
              </div>
            )}
            {attached.length > 0 && (
              <div className="attached">
                {attached.map((a) => (
                  <span key={a.name} className="attached-item">
                    <Thumb item={a} />
                    <button className="remove" aria-label={`Remove ${a.name}`}
                      onClick={() => setAttached((prev) => prev.filter((p) => p.name !== a.name))}>×</button>
                  </span>
                ))}
              </div>
            )}
            <div className="input-row">
              <button className="attach" onClick={() => picker.current.click()} aria-label="Attach files" title="Attach invoices or an .xlsx">
                <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"
                  d="M20 11.5 12.4 19a5 5 0 0 1-7.1-7.1l8-8a3.4 3.4 0 0 1 4.8 4.8l-8 8a1.7 1.7 0 0 1-2.4-2.4l7.3-7.3" /></svg>
              </button>
              <input ref={picker} type="file" multiple hidden accept={ACCEPT} onChange={(e) => { addFiles(e.target.files); e.target.value = '' }} />
              <textarea
                rows={1} value={draft} placeholder={attached.length ? 'Tell me what to do with these…' : 'Ask about invoices, or attach some…'}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }} />
              <button className="send" onClick={() => send()} disabled={busy || (!draft.trim() && !attached.length)}>
                {busy ? 'Working…' : 'Send'}
              </button>
            </div>
            <p className="hint">PDF, PNG, JPG or HEIC invoices, and .xlsx spreadsheets. Drag files onto the chat, or use the clip.</p>
          </div>
        </section>

        <aside className="sheet" aria-label="Spreadsheet">
          {workbook ? (
            <>
              <div className="sheet-head">
                <h2>{workbook}</h2>
                <a className="secondary" href={`${API}/download/${encodeURIComponent(workbook)}`}>Download .xlsx</a>
              </div>
              <p className="sheet-meta">{sheet.rows.length} rows, {sheet.agent_rows.length} written by the agent in this chat</p>
              <div className="table-wrap">
                <table>
                  <thead><tr><th className="rownum" />{sheet.columns.map((c) => <th key={c} className={AMOUNT.test(c) ? 'num' : ''}>{c}</th>)}</tr></thead>
                  <tbody>
                    {sheet.rows.map((r, i) => {
                      const n = i + 2
                      const review = statusCol >= 0 && /review/i.test(r[statusCol])
                      return (
                        <tr key={n} className={`${sheet.agent_rows.includes(n) ? 'new' : ''} ${review ? 'review' : ''}`}>
                          <td className="rownum">{n}</td>
                          {r.map((v, j) => <td key={j} className={AMOUNT.test(sheet.columns[j]) ? 'num' : ''}>{AMOUNT.test(sheet.columns[j]) ? money(v) : v}</td>)}
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
              {sheet.review.length > 0 && (
                <div className="review-list">
                  <h3>Waiting for a person</h3>
                  <ul>{sheet.review.map((x, i) => <li key={i}><b>{x.file}</b>: {x.reason}</li>)}</ul>
                </div>
              )}
            </>
          ) : (
            <div className="sheet-empty">
              <h2>Your spreadsheet</h2>
              <p>When the agent writes to a spreadsheet, it appears here as it fills up, ready to download.</p>
            </div>
          )}
        </aside>
      </main>
    </div>
  )
}
