import { useEffect, useState } from 'react'

const API = 'http://localhost:8000'

// Demo alarms: each one should make the agent take a different set of actions.
const SCENARIOS = [
  { machine_id: 'M5X-01', code: 'AL-2104', label: 'M5X-01 · spindle over-temp (3rd time)' },
  { machine_id: 'M5X-02', code: 'AL-2104', label: 'M5X-02 · spindle over-temp (1st time)' },
  { machine_id: 'LM-01', code: 'AL-5120', label: 'LM-01 · laser power low' },
  { machine_id: 'M4X-01', code: 'AL-1150', label: 'M4X-01 · coolant low' },
  { machine_id: 'VS-01', code: 'AL-9999', label: 'VS-01 · unknown alarm' },
]

export default function App() {
  const [board, setBoard] = useState(null)
  const [run, setRun] = useState(null) // {report, steps} from the last alarm
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  // Load machine statuses and everything the agent has done so far.
  async function loadBoard() {
    try {
      const res = await fetch(`${API}/board`)
      setBoard(await res.json())
      setError('')
    } catch {
      setError('Backend not running. Start it with: uv run uvicorn api:app --reload --port 8000')
    }
  }

  // Fire an alarm and let the agent handle it.
  async function fireAlarm(s) {
    setBusy(s.label)
    setRun(null)
    try {
      const res = await fetch(`${API}/alarm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ machine_id: s.machine_id, code: s.code }),
      })
      setRun(await res.json())
    } catch {
      setError('Could not reach the backend.')
    }
    setBusy('')
    loadBoard()
  }

  // Clear everything the agent did.
  async function resetPlant() {
    await fetch(`${API}/reset`, { method: 'POST' })
    setRun(null)
    loadBoard()
  }

  useEffect(() => { loadBoard() }, [])

  return (
    <div className="page">
      <header>
        <h1>Machine-Down Responder</h1>
        <p>An alarm fires → the agent follows the SOP and acts. You review every action.</p>
      </header>

      {error && <div className="error">{error}</div>}

      <section>
        <h2>Machines</h2>
        <div className="machines">
          {board?.machines.map((m) => (
            <div key={m.machine_id} className={`machine ${m.status === 'HOLD' ? 'hold' : 'ok'}`}>
              <strong>{m.machine_id}</strong>
              <span>{m.name}</span>
              <span className="status">{m.status}</span>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2>Fire an alarm</h2>
        <div className="buttons">
          {SCENARIOS.map((s) => (
            <button key={s.label} disabled={!!busy} onClick={() => fireAlarm(s)}>{s.label}</button>
          ))}
          <button className="reset" disabled={!!busy} onClick={resetPlant}>Reset plant</button>
        </div>
        {busy && <p className="busy">Agent is handling “{busy}”…</p>}
      </section>

      {run && (
        <section className="two-col">
          <div>
            <h2>What the agent did</h2>
            <ol className="steps">
              {run.steps.map((s, i) => (
                <li key={i} className={s.kind}>
                  <span className="tag">{s.kind === 'act' ? 'ACTION' : 'READ'}</span>
                  <code>{s.tool}</code>
                  <div className="result">{s.result}</div>
                </li>
              ))}
            </ol>
          </div>
          <div>
            <h2>Agent report</h2>
            <div className="card report">{run.report}</div>
          </div>
        </section>
      )}

      {board && (
        <section className="two-col">
          <div>
            <h2>Work orders</h2>
            {board.work_orders.length === 0 && <p className="muted">None yet.</p>}
            {board.work_orders.map((w) => (
              <div key={w.wo_id} className="card">
                <strong>{w.wo_id}</strong> · {w.machine_id} · {w.code} · <b>{w.priority}</b>
                <div>{w.summary}</div>
              </div>
            ))}
            <h2>Quarantine</h2>
            {board.quarantine.length === 0 && <p className="muted">None.</p>}
            {board.quarantine.map((q, i) => (
              <div key={i} className="card">{q.machine_id}: {q.reason}</div>
            ))}
          </div>
          <div>
            <h2>Messages sent</h2>
            {board.notifications.length === 0 && <p className="muted">None yet.</p>}
            {board.notifications.map((n, i) => (
              <div key={i} className="card"><strong>To {n.to}</strong> · {n.time}<div>{n.message}</div></div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
