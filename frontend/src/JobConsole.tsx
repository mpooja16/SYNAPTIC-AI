import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'

type Job = { id: string; status: string; attempts: number; run_id: string | null; error: string | null }
type Action = 'publish_summary' | 'allocate_compute' | 'archive_draft'

export function JobConsole({ select, refresh }: { select: (id: string | null) => void; refresh: () => Promise<void> }) {
  const [jobs, setJobs] = useState<Job[]>([])
  const [text, setText] = useState('')
  const [action, setAction] = useState<Action>('publish_summary')
  const [resource, setResource] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const key = useRef(crypto.randomUUID())
  const load = useCallback(async () => {
    try { setJobs(await api<Job[]>('/jobs')) }
    catch (e) { setError((e as Error).message) }
  }, [])
  useEffect(() => {
    void load()
    const timer = window.setInterval(() => void load(), 3000)
    return () => window.clearInterval(timer)
  }, [load])
  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true); setError('')
    try {
      await api('/jobs', { idempotency_key: key.current, proposal: { text, action, target_resource: resource || null } })
      key.current = crypto.randomUUID()
      setText(''); setResource('')
      await load()
    } catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  async function inspect(id: string) {
    try { await refresh(); select(id) }
    catch (e) { setError((e as Error).message) }
  }
  return <section className="panel form">
    <h2>Worker queue</h2>
    <p>Submit an evaluation to a local worker. Jobs only evaluate proposals and never execute resource actions.</p>
    <form onSubmit={e => void submit(e)}>
      <label>Intent statement<textarea required minLength={3} maxLength={2000} value={text} onChange={e => setText(e.target.value)}/></label>
      <label>Action<select value={action} onChange={e => setAction(e.target.value as Action)}>
        <option value="publish_summary">Publish summary</option>
        <option value="allocate_compute">Allocate compute</option>
        <option value="archive_draft">Archive draft</option>
      </select></label>
      <label>Target resource<input maxLength={100} value={resource} onChange={e => setResource(e.target.value)}/></label>
      <button className="primary" disabled={busy}>Queue evaluation</button>
    </form>
    {error && <p role="alert">{error}</p>}
    <h3>Recent jobs</h3>
    {!jobs.length && <p>No queued evaluations yet.</p>}
    {jobs.map(j => <div className="distribution" key={j.id}>
      <span>{j.id.slice(0, 8)} · {j.status} · attempt {j.attempts}</span>
      {j.error && <span>{j.error}</span>}
      {j.run_id && <button className="secondary" onClick={() => void inspect(j.run_id!)}>Select result</button>}
    </div>)}
  </section>
}
