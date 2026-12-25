import { useEffect, useState } from 'react'
import { api } from './api'

type Operations = { jobs_by_status: Record<string, number>; recent_workers: number; worker_window_seconds: number; total_runs: number; mode: string
  workers: { id: string; last_seen: number; status: string }[]
  agents: Record<string, { count: number; failed: number; timeouts: number; mean_duration_ms: number }>
  queue_depth: number; active_jobs: number; failed_jobs: number; mean_job_elapsed_seconds: number | null
  recent_jobs: { id: string; status: string; updated: number; error: string | null }[] }

export function OperationsPanel() {
  const [data, setData] = useState<Operations | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    const load = () => api<Operations>('/operations').then(d => { if (active) { setData(d); setError('') } })
      .catch((e: Error) => { if (active) setError(e.message) })
    void load()
    const timer = window.setInterval(() => void load(), 5000)
    return () => { active = false; window.clearInterval(timer) }
  }, [])
  return <section className="panel">
    <h2>Operations monitor</h2>
    {error && <p role="alert">{error}</p>}
    {data && <>
      <p>Runtime {data.mode}</p>
      <p>Workers seen in the last {data.worker_window_seconds}s <strong>{data.recent_workers}</strong></p>
      <p>Persisted evaluations <strong>{data.total_runs}</strong></p>
      <p>Queue depth <strong>{data.queue_depth}</strong> · Active jobs <strong>{data.active_jobs}</strong> · Failed jobs <strong>{data.failed_jobs}</strong></p>
      <p>Mean completed job elapsed time {data.mean_job_elapsed_seconds?.toFixed(2) ?? 'Unavailable'} seconds</p>
      <h3>Queue status</h3>
      {['queued', 'running', 'completed', 'failed'].map(s => <p key={s}>{s} <strong>{data.jobs_by_status[s] ?? 0}</strong></p>)}
      <h3>Worker activity</h3>
      {data.workers.map(w => <p key={w.id}>{w.id.slice(0, 8)} · {w.status} · {new Date(w.last_seen * 1000).toLocaleString()}</p>)}
      <h3>Agent statistics</h3>
      {Object.entries(data.agents).map(([name, a]) => <p key={name}>{name} · {a.count} calls · {a.failed} failures · {a.timeouts} timeouts · {a.mean_duration_ms.toFixed(2)} ms mean</p>)}
      <h3>Recent jobs</h3>
      {data.recent_jobs.map(j => <p key={j.id}>{j.id.slice(0, 8)} · {j.status} · {new Date(j.updated * 1000).toLocaleString()} {j.error}</p>)}
    </>}
  </section>
}
