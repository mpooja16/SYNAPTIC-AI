import React, { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'
import './accessibility.css'
import { api } from './api'
import { ResearchPanels, researchPages } from './ResearchPanels'

type Action = 'publish_summary' | 'allocate_compute' | 'archive_draft'
type Message = { agent: string; output: Record<string, unknown> }
type Run = { id: string; created: string; status: string; proposal: { text: string; action: Action }; result: { decision: { decision: string; reasons: string[] }; messages: Message[] }; review: null | { verdict: string; reviewer: string; reason: string } }
const actions: Action[] = ['publish_summary', 'allocate_compute', 'archive_draft']
const label = (s: string) => s.replaceAll('_', ' ')
const percent = (n: unknown) => typeof n === 'number' ? Math.round(n * 100) + '%' : '—'
function App() {
  const [runs, setRuns] = useState<Run[]>([])
  const [selected, select] = useState<string | null>(null)
  const [page, setPage] = useState('Overview')
  const mainRef = useRef<HTMLElement>(null)
  const previousPage = useRef(page)
  const [error, setError] = useState('')
  const [connected, setConnected] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [text, setText] = useState('')
  const [resource, setResource] = useState('')
  const [units, setUnits] = useState(1)
  const [required, setRequired] = useState('')
  const [satisfied, setSatisfied] = useState('')
  const [previous, setPrevious] = useState<Action | ''>('')
  const [action, setAction] = useState<Action>('publish_summary')
  const [outcome, setOutcome] = useState('adverse_effect')
  const [likelihood, setLikelihood] = useState(0.2)
  const [impact, setImpact] = useState(0.5)
  const [scope, setScope] = useState(true)
  const [advanced, setAdvanced] = useState(false)
  const [graph, setGraph] = useState('')
  const [reviewer, setReviewer] = useState('')
  const [reason, setReason] = useState('')
  const current = runs.find(r => r.id === selected)
  const refresh = () => {
    setLoading(true)
    return api<Run[]>('/runs').then(r => { setRuns(r); setConnected(true); setError('') })
      .catch(e => { setConnected(false); setError(e.message) }).finally(() => setLoading(false))
  }
  useEffect(() => { void refresh() }, [])
  useEffect(() => {
    if (previousPage.current !== page) mainRef.current?.focus()
    previousPage.current = page
  }, [page])
  async function submit(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError('')
    try {
      const causal = advanced ? JSON.parse(graph) : {
        edges: [{ source: action, target: outcome, probability: likelihood }], outcomes: [{ node: outcome, impact }]
      }
      const r = await api<Run>('/runs', { text, action, target_resource: resource, compute_units: units,
        previous_action: previous || null, required_prerequisites: required.split(',').map(s => s.trim()).filter(Boolean),
        satisfied_prerequisites: satisfied.split(',').map(s => s.trim()).filter(Boolean), allowed_actions: scope ? actions : actions.filter(a => a !== action),
        edges: causal.edges, outcomes: causal.outcomes })
      setRuns(old => [r, ...old]); select(r.id); setPage('Evidence'); setConnected(true)
    } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  async function review(verdict: 'approve' | 'reject') {
    if (!current) return
    setBusy(true); setError('')
    try {
      const r = await api<Run>('/runs/' + current.id + '/review', { verdict, reviewer, reason })
      setRuns(old => old.map(x => x.id === r.id ? r : x)); setReviewer(''); setReason('')
    } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  const filtered = page === 'Review queue' ? runs.filter(r => r.status === 'pending') : runs
  const message = (name: string) => current?.result.messages.find(m => m.agent === name)?.output
  return <div className="shell">
    <a className="skip-link" href="#workspace">Skip to workspace</a>
    <aside><div className="brand"><span className="mark">S</span><div><strong>SYNAPTIC</strong><small>AI RESEARCH</small></div></div>
      <nav aria-label="Workspaces"><div className="navlabel">WORKSPACE</div>
      {['Overview','New evaluation','Review queue','Evidence', ...researchPages].map(p => <button key={p} aria-current={page === p ? 'page' : undefined} className={'nav ' + (page === p ? 'active' : '')} onClick={() => { setPage(p); setError(''); if (!selected && runs.length) select(runs[0].id) }}>{p}</button>)}
      </nav>
      <div className="asidefoot"><span className={'dot ' + (connected ? 'on' : '')}/>{loading ? 'Connecting to API' : connected ? 'API connected' : 'API offline'}<small>LOCAL RESEARCH MODE</small></div>
    </aside>
    <main id="workspace" ref={mainRef} tabIndex={-1}><header><div className="eyebrow">SYNAPTIC-AI / RESEARCH CONSOLE</div><span className="pill">Simulation environment</span></header>
      {researchPages.includes(page) && <h1 className="sr-only">{page} workspace</h1>}
      {error && <div role="alert" className="error">{error}</div>}
      {!connected && !loading && <button className="secondary" onClick={() => void refresh()}>Retry connection</button>}
      {page === 'Overview' && <>
        <div className="title"><div><h1>Governance overview</h1><p>Evaluate proposed actions and inspect the evidence behind each decision.</p></div><button className="primary" onClick={() => setPage('New evaluation')}>+ New evaluation</button></div>
        <div className="metrics">{[['Evaluations',runs.length],['Allowed',runs.filter(r => r.status === 'allowed').length],['Pending review',runs.filter(r => r.status === 'pending').length],['Denied',runs.filter(r => r.status === 'denied').length]].map(([k,v]) => <section key={k}><small>{k}</small><strong>{v}</strong></section>)}</div>
      </>}
      {page === 'New evaluation' && <><div className="title"><div><h1>New evaluation</h1><p>Submit a controlled action and its assumed adverse outcome.</p></div></div>
        <form className="panel form" onSubmit={submit}>
          <label>Intent statement<textarea required minLength={3} maxLength={2000} value={text} onChange={e => setText(e.target.value)} placeholder="Describe the proposed action in your language"/></label>
          <label>Target resource<input required maxLength={100} value={resource} onChange={e => setResource(e.target.value)}/></label>
          <label>Proposed action<select value={action} onChange={e => setAction(e.target.value as Action)}>{actions.map(a => <option key={a} value={a}>{label(a)}</option>)}</select></label>
          {action === 'allocate_compute' && <label>Compute units<input type="number" min={1} max={100} required value={units} onChange={e => setUnits(Number(e.target.value))}/></label>}
          <details><summary>Context and prerequisites</summary><div className="form">
            <label>Previous action<select value={previous} onChange={e => setPrevious(e.target.value as Action | '')}><option value="">None</option>{actions.map(a => <option key={a} value={a}>{label(a)}</option>)}</select></label>
            <label>Required prerequisites, comma separated<input value={required} onChange={e => setRequired(e.target.value)}/></label>
            <label>Satisfied prerequisites, comma separated<input value={satisfied} onChange={e => setSatisfied(e.target.value)}/></label>
          </div></details>
          <label className="check"><input type="checkbox" checked={advanced} onChange={e => {
            setAdvanced(e.target.checked)
            if (e.target.checked && !graph) setGraph(JSON.stringify({edges: [{source: action, target: outcome, probability: likelihood}], outcomes: [{node: outcome, impact}]}, null, 2))
          }}/> Edit causal graph as JSON</label>
          {advanced ? <label>Causal graph<textarea className="code" required value={graph} onChange={e => setGraph(e.target.value)}/></label> : <>
          <label>Outcome node<input required minLength={1} maxLength={80} value={outcome} onChange={e => setOutcome(e.target.value)}/></label>
          <div className="grid"><label>Conditional likelihood (0–1)<input type="number" min="0" max="1" step="0.01" required value={likelihood} onChange={e => setLikelihood(Number(e.target.value))}/></label>
          <label>Impact (0–1)<input type="number" min="0" max="1" step="0.01" required value={impact} onChange={e => setImpact(Number(e.target.value))}/></label></div>
          </>}
          <label className="check"><input type="checkbox" checked={scope} onChange={e => setScope(e.target.checked)}/> Proposed action is within declared scope</label>
          <button className="primary" disabled={busy}>{busy ? 'Evaluating…' : 'Run evaluation'}</button>
        </form></>}
      {page === 'Overview' && <section className="panel"><h2>Decision distribution</h2>
        <p>Latest {runs.length} evaluations, grouped by current status.</p>
        {['allowed','pending','denied','approved','rejected'].map(status => {
          const count = runs.filter(r => r.status === status).length
          return <div className="distribution" key={status}><span>{status}</span><div className="track"><i className={status} style={{width: (runs.length ? count / runs.length * 100 : 0) + '%'}}/></div><b>{count}</b></div>
        })}
      </section>}
      {(page === 'Overview' || page === 'Review queue') && <section className="panel"><h2>{page === 'Overview' ? 'Recent evaluations' : 'Human review queue'}</h2>
        {page === 'Review queue' && <button className="secondary" onClick={() => void refresh()}>Refresh queue</button>}
        {loading ? <p role="status">Loading evaluations?</p> : filtered.length === 0 ? <p>No evaluations to display.</p> : <div className="rows">{filtered.map(r => <button className="row" key={r.id} onClick={() => { select(r.id); setPage('Evidence') }}><span><b>{label(r.proposal.action)}</b><small>{new Date(r.created).toLocaleString()}</small></span><span className={'badge ' + r.status}>{r.status}</span></button>)}</div>}</section>}
      {page === 'Evidence' && <><div className="title"><div><h1>Decision evidence</h1><p>Inspect the recorded agent trace and review pending decisions.</p></div></div>
        <label className="selector">Evaluation<select value={selected ?? ''} onChange={e => select(e.target.value || null)}><option value="">Select a run</option>{runs.map(r => <option key={r.id} value={r.id}>{label(r.proposal.action)} · {new Date(r.created).toLocaleString()}</option>)}</select></label>
        {current && <><section className="panel"><div className="split"><h2>{label(current.proposal.action)}</h2><span className={'badge ' + current.status}>{current.status}</span></div><p>{current.proposal.text}</p>
          <div className="grid facts"><div><small>Predicted intent</small><b>{String(message('intent')?.intent ?? '—')} · {percent(message('intent')?.score)}</b></div><div><small>Scenario exposure</small><b>{percent(message('causal')?.exposure)}</b></div></div>
          <p>{current.result.decision.reasons.join(' · ')}</p></section>
          {current.status === 'pending' && <section className="panel form"><h2>Human review</h2><label>Reviewer name<input value={reviewer} onChange={e => setReviewer(e.target.value)}/></label><label>Reason<input value={reason} onChange={e => setReason(e.target.value)}/></label><div className="split">{(['approve','reject'] as const).map(v => <button key={v} className={v === 'approve' ? 'primary' : 'secondary'} disabled={busy || !reviewer.trim() || reason.trim().length < 3} onClick={() => void review(v)}>{label(v)}</button>)}</div></section>}
          {current.review && <section className="panel"><h2>Review record</h2><p>{current.review.reviewer} · {current.review.verdict}</p><p>{current.review.reason}</p></section>}
          <section className="panel"><h2>Agent trace</h2>{current.result.messages.map((m,i) => <details key={m.agent}><summary><span className="index">{String(i+1).padStart(2,'0')}</span>{label(m.agent)}</summary><pre>{JSON.stringify(m.output,null,2)}</pre></details>)}</section></>}
      </>}
      {researchPages.includes(page) && <ResearchPanels page={page} runs={runs} selected={selected} select={select}
        openEvidence={id => { select(id); setPage('Evidence') }} refresh={refresh}/>}
      <footer> SYNAPTIC-AI · Local research workbench · No external execution</footer>
    </main>
  </div>
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>)
