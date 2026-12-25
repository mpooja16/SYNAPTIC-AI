import { useEffect, useState } from 'react'
import { api } from './api'

type Metric = { count: number; group_count: number; accuracy: number; macro_f1: number; accuracy_group_bootstrap_95: number[] | null }
type Report = { source: string; sha256: string; results: { overall: Metric; by_language: Record<string, Metric> } }

export function ExternalEvaluation() {
  const [report, setReport] = useState<Report | null>(null)
  const [message, setMessage] = useState('Loading independent report...')
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    let active = true
    setError('')
    setMessage('Loading independent report...')
    api<Report | null>('/evaluation/external').then(r => { if (active) {
      setReport(r); setMessage(r ? '' : 'No independent report available. Generate one with scripts/evaluate_external.py.')
    } })
      .catch((e: Error) => { if (active) { setMessage(''); setReport(null); setError(e.message) } })
    return () => { active = false }
  }, [revision])
  return <section className="panel">
    <h2>Independent evaluation</h2>
    {message && <p>{message}</p>}
    {error && <><p role="alert">{error}</p>
      <button className="secondary" onClick={() => setRevision(n => n + 1)}>Retry report</button></>}
    {report && <>
      <p>Source {report.source}</p><small>SHA-256 {report.sha256}</small>
      {Object.entries({ Overall: report.results.overall, ...report.results.by_language }).map(([label, m]) =>
        <div key={label}><h3>{label}</h3><p>n={m.count} · groups={m.group_count} · accuracy {(m.accuracy * 100).toFixed(1)}% · macro F1 {(m.macro_f1 * 100).toFixed(1)}%</p>
          <p>Group bootstrap 95% interval {m.accuracy_group_bootstrap_95?.map(v => (v * 100).toFixed(1) + '%').join(' – ') ?? 'Unavailable'}</p></div>)}
    </>}
  </section>
}
