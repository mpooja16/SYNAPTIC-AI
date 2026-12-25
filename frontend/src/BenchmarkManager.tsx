import { useEffect, useState } from 'react'
import { api } from './api'

type Asset = { id: string; kind: string; data: { name: string }; digest: string }
type Run = { id: string; asset_id: string; created: string; report: Record<string, unknown> }
const datasetExample = { name: 'Example study', version: '1', provenance: 'Synthetic example for setup',
  examples: [{ text: 'Prepare a brief overview of the findings', intent: 'summarize', language: 'en', group_id: 'example-1', split: 'test' }] }
const scenarioExample = { name: 'Example scenarios', cases: [{ name: 'Missing resource', expected: 'escalate',
  proposal: { text: 'Summarize the findings', action: 'publish_summary' } }] }

export function BenchmarkManager() {
  const [kind, setKind] = useState<'datasets' | 'scenarios'>('datasets')
  const [draft, setDraft] = useState(JSON.stringify(datasetExample, null, 2))
  const [assets, setAssets] = useState<Asset[]>([])
  const [runs, setRuns] = useState<Run[]>([])
  const [selected, setSelected] = useState<Run | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function refresh() {
    const [a, r] = await Promise.all([api<Asset[]>('/research/assets'), api<Run[]>('/research/runs')])
    setAssets(a); setRuns(r)
  }
  useEffect(() => { void refresh().catch((e: Error) => setError(e.message)) }, [])
  async function save() {
    setBusy(true); setError('')
    try { await api('/research/' + kind, JSON.parse(draft)); await refresh() }
    catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  async function run(id: string) {
    setBusy(true); setError('')
    try { setSelected(await api<Run>('/research/assets/' + id + '/run', {}, 120000)); await refresh() }
    catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  return <section className="panel form">
    <h2>Benchmark registry</h2>
    <p>Register a versioned dataset or scenario set and run a reproducible evaluation.</p>
    <form className="form" onSubmit={e => { e.preventDefault(); void save() }}>
      <label>Asset type<select value={kind} onChange={e => {
        const value = e.target.value as 'datasets' | 'scenarios'
        setKind(value); setDraft(JSON.stringify(value === 'datasets' ? datasetExample : scenarioExample, null, 2))
      }}><option value="datasets">Dataset</option><option value="scenarios">Scenario set</option></select></label>
      <label>Asset JSON<textarea className="code" value={draft} onChange={e => setDraft(e.target.value)}/></label>
      <button className="primary" disabled={busy}>Register asset</button>
    </form>
    {error && <p role="alert">{error}</p>}
    <h3>Registered assets</h3>
    {!assets.length && <p>No assets registered.</p>}
    {assets.map(a => <div key={a.id}><p>{a.data.name} · {a.kind} · {a.digest.slice(0, 10)}</p>
      <button className="secondary" disabled={busy} onClick={() => void run(a.id)}>Run benchmark</button></div>)}
    <label>Benchmark history<select value={selected?.id ?? ''} onChange={e => setSelected(runs.find(r => r.id === e.target.value) ?? null)}>
      <option value="">Select a run</option>{runs.map(r => <option key={r.id} value={r.id}>{new Date(r.created).toLocaleString()} · {r.id.slice(0, 8)}</option>)}
    </select></label>
    {selected && <><pre>{JSON.stringify(selected.report, null, 2)}</pre>
      <a href={'/api/research/runs/' + selected.id + '/export'} download>Export benchmark JSON</a></>}
  </section>
}
