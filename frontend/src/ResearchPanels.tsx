import React, { useEffect, useState } from 'react'
import { api as call } from './api'
import { CausalExperiments } from './CausalExperiments'
import { JobConsole } from './JobConsole'
import { ExternalEvaluation } from './ExternalEvaluation'
import { OperationsPanel } from './OperationsPanel'
import { BenchmarkPanel } from './BenchmarkPanel'

type Message = { agent: string; output: Record<string, unknown>; duration_ms?: number; state?: string }
type Run = { id: string; created: string; status: string; proposal: { text: string; action: string }; result: { decision: { decision: string; reasons: string[] }; messages: Message[] } }
type Calibration = { negative_log_likelihood: number; multiclass_brier: number; ece_five_equal_width_bins: number }
type Report = { training_count: number; calibration_temperature?: number; splits: Record<string, { calibration?: {raw: Calibration; temperature_scaled: Calibration}; character_and_word: { overall: Metric; by_language: Record<string, Metric> }; word_only: { overall: Metric }; majority: { overall: Metric } }> }
type Metric = { count: number; accuracy: number; macro_f1: number }
type Event = { created: string; kind: string; detail: unknown }
const pct = (n: number) => (n * 100).toFixed(1) + '%'
export const researchPages = ['Intent analysis', 'Context reasoning', 'Agent monitor', 'Worker queue', 'Operations monitor', 'Causal analysis', 'Causal experiments', 'Governance console', 'Audit investigation', 'Historical analytics', 'Model evaluation', 'Research benchmarks', 'System configuration']

export function ResearchPanels({page, runs, selected, select, openEvidence, refresh}: {page: string; runs: Run[]; selected: string | null; select: (id: string | null) => void; openEvidence: (id: string) => void; refresh: () => Promise<void>}) {
  const [report, setReport] = useState<Report | null>(null)
  const [config, setConfig] = useState<unknown>(null)
  const [resources, setResources] = useState<unknown[]>([])
  const [events, setEvents] = useState<Event[]>([])
  const [execution, setExecution] = useState<unknown>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const [resourceId, setResourceId] = useState('')
  const [content, setContent] = useState('')
  const [revision, setRevision] = useState(0)
  const [alternative, setAlternative] = useState('')
  const [comparison, setComparison] = useState<unknown>(null)
  const run = runs.find(r => r.id === selected)
  useEffect(() => {
    let active = true
    setLoading(true)
    const load = async () => {
      if (page === 'Causal experiments' || page === 'Worker queue' || page === 'Operations monitor' || page === 'Research benchmarks') return
      if (page === 'Model evaluation') {
        const data = await call<Report>('/evaluation'); if (active) setReport(data)
      } else if (page === 'System configuration') {
        const [c, r] = await Promise.all([call<unknown>('/config'), call<unknown[]>('/resources')])
        if (active) { setConfig(c); setResources(r) }
      } else if (selected) {
        const [e, x] = await Promise.all([call<Event[]>('/runs/' + selected + '/events'), call<unknown>('/runs/' + selected + '/execution')])
        if (active) { setEvents(e); setExecution(x) }
      }
    }
    void load().catch(e => {if (active) setError(e.message)}).finally(() => {if (active) setLoading(false)})
    return () => { active = false }
  }, [page, selected, revision])
  useEffect(() => { setError(''); setNotice(''); setAlternative(''); setComparison(null) }, [page, selected])
  async function compare() {
    try {
      setError('')
      const result = await call('/scenarios/compare', {baseline: run?.proposal, alternative: JSON.parse(alternative)})
      setComparison(result)
    } catch (e) { setError((e as Error).message) }
  }
  async function explain() {
    try {
      setError('')
      const result = await call('/runs/' + selected + '/explanation', {})
      setNotice(JSON.stringify(result)); setRevision(v => v+1)
    } catch (e) { setError((e as Error).message) }
  }
  async function createResource(e: React.FormEvent) {
    e.preventDefault()
    try { await call('/resources', {id: resourceId, content}); setResourceId(''); setContent(''); setRevision(v => v+1) }
    catch (e) { setError((e as Error).message) }
  }
  async function execute() {
    try {
      const result = await call('/runs/' + selected + '/execute', {})
      setExecution(result); setNotice('Local action verified.'); setRevision(v => v+1); await refresh()
    } catch (e) { setError((e as Error).message); await refresh() }
  }
  const agent = ({'Intent analysis':'intent','Context reasoning':'context','Causal analysis':'causal','Governance console':'governance'} as Record<string,string>)[page]
  const message = run?.result.messages.find(m => m.agent === agent)
  const paths = (run?.result.messages.find(m => m.agent === 'causal')?.output.paths ?? []) as {nodes: string[]; exposure: number}[]
  if (page === 'Worker queue') return <JobConsole select={id => { if (id) openEvidence(id) }} refresh={refresh}/>
  if (page === 'Operations monitor') return <OperationsPanel/>
  if (page === 'Research benchmarks') return <BenchmarkPanel/>
  if (page === 'Causal experiments') return <CausalExperiments />
  return <>
    <div className="title"><div><h1>{page}</h1><p>Inspect recorded research evidence and local simulation state.</p></div></div>
    {error && <div role="alert" className="error">{error}</div>}
    {notice && <p role="status">{notice}</p>}
    {loading && <p role="status">Loadingâ€¦</p>}
    {page === 'System configuration' ? <>
      <section className="panel"><h2>Active policy</h2><pre>{JSON.stringify(config, null, 2)}</pre></section>
      <form className="panel form" onSubmit={createResource}><h2>Local resource registry</h2>
        <label>Resource ID<input required maxLength={100} value={resourceId} onChange={e => setResourceId(e.target.value)}/></label>
        <label>Resource content<textarea required maxLength={10000} value={content} onChange={e => setContent(e.target.value)}/></label>
        <button className="primary">Create local resource</button>
      </form><section className="panel"><h2>Registered resources</h2><pre>{JSON.stringify(resources, null, 2)}</pre></section>
    </> : page === 'Model evaluation' ? <section className="panel"><h2>Held-out intent evaluation</h2>
      {report && Object.entries(report.splits).map(([split, models]) => <div key={split}><h3>{split}</h3>
        {(['character_and_word','word_only','majority'] as const).map(name => {
          const metric = name === 'character_and_word' ? models[name].overall : models[name].overall
          return <div className="distribution" key={name}><span>{name.replaceAll('_',' ')}</span><div className="track"><i style={{width:pct(metric.accuracy)}}/></div><b>{pct(metric.accuracy)}</b></div>
        })}
        {models.calibration && <div><h4>Confidence calibration</h4>
          <p>Validation-selected temperature {report.calibration_temperature}</p>
          {(['raw', 'temperature_scaled'] as const).map(kind => <p key={kind}>{kind.replaceAll('_', ' ')}:
            {' '}NLL {models.calibration![kind].negative_log_likelihood.toFixed(3)},
            {' '}Brier {models.calibration![kind].multiclass_brier.toFixed(3)},
            {' '}ECE {pct(models.calibration![kind].ece_five_equal_width_bins)}</p>)}
        </div>}
        <p>Full model by language</p>{Object.entries(models.character_and_word.by_language).map(([lang,m]) => <p key={lang}>{lang} Â· n={m.count} Â· accuracy {pct(m.accuracy)} Â· F1 {pct(m.macro_f1)}</p>)}
      </div>)}
      <p>Small synthetic dataset. Results do not establish real-world performance.</p>
      <ExternalEvaluation />
    </section> : page === 'Historical analytics' ? <section className="panel"><h2>Latest {runs.length} evaluations</h2>
      {['allowed','pending','approved','denied','rejected','escalated','expired'].map(status => {
        const count = runs.filter(r => r.status === status).length
        return <div className="distribution" key={status}><span>{status}</span><div className="track"><i style={{width:(runs.length ? count/runs.length*100 : 0)+'%'}}/></div><b>{count}</b></div>
      })}
      <h3>Declared exposure distribution</h3>
      {['Low (< 0.3)', 'Review range (0.3?0.7)', 'High (? 0.7)', 'Unavailable'].map((name, i) => {
        const count = runs.filter(r => {
          const value = r.result.messages.find(m => m.agent === 'causal')?.output.exposure
          const bucket = typeof value !== 'number' ? 3 : value < 0.3 ? 0 : value < 0.7 ? 1 : 2
          return bucket === i
        }).length
        return <div className="distribution" key={name}><span>{name}</span><div className="track"><i style={{width:(runs.length ? count/runs.length*100 : 0)+'%'}}/></div><b>{count}</b></div>
      })}
      <p>Display bands use fixed research ranges. Active policy thresholds may differ.</p>
    </section> : <>
      <label className="selector">Evaluation<select value={selected ?? ''} onChange={e => select(e.target.value || null)}>
        <option value="">Select a run</option>{runs.map(r => <option key={r.id} value={r.id}>{r.proposal.action} Â· {new Date(r.created).toLocaleString()}</option>)}
      </select></label>
      {!run ? <section className="panel"><p>Select an evaluation to inspect its evidence.</p></section> : <>
        {agent && <section className="panel"><h2>{page}</h2><pre>{JSON.stringify(message?.output, null, 2)}</pre></section>}
        {page === 'Agent monitor' && <section className="panel"><h2>Execution timeline</h2>{run.result.messages.map((m,i) => <div className="distribution" key={m.agent}><span>{i+1}. {m.agent}</span><span>{m.state ?? 'completed'}</span><b>{m.duration_ms ?? 'â€”'} ms</b></div>)}</section>}
        {page === 'Causal analysis' && <section className="panel"><h2>Declared causal paths</h2>{paths.map((p,i) => <div className="path" key={i}>{p.nodes.map((node,j) => <React.Fragment key={j}>{j > 0 && <span> â†’ </span>}<b>{node}</b></React.Fragment>)} <small>Exposure {pct(p.exposure)}</small></div>)}</section>}
        {page === 'Causal analysis' && <section className="panel form"><h2>Scenario comparison</h2>
          <p>Change the declared proposal or graph to compare policy outcomes.</p>
          {!alternative ? <button className="secondary" onClick={() => setAlternative(JSON.stringify(run.proposal, null, 2))}>Copy baseline into editor</button> : <>
            <label>Alternative proposal<textarea className="code" value={alternative} onChange={e => setAlternative(e.target.value)}/></label>
            <button className="primary" onClick={() => void compare()}>Compare scenarios</button>
          </>}
          {comparison != null && <pre>{JSON.stringify(comparison, null, 2)}</pre>}
        </section>}
        {page === 'Governance console' && <section className="panel form"><h2>Runtime disposition</h2><p>{run.status} Â· {run.result.decision.reasons.join(' Â· ')}</p>
          {['allowed','approved'].includes(run.status) && !execution && <>
            <button className="primary" onClick={() => void execute()}>Execute local action</button>
          </>}
          {execution != null && <pre>{JSON.stringify(execution,null,2)}</pre>}
          {run.status === 'pending' && <p>Use the Review queue to record a human decision.</p>}
        </section>}
        {page === 'Audit investigation' && <section className="panel"><h2>Persistent audit events</h2><button className="secondary" onClick={() => void explain()}>Generate decision summary</button>{events.map((e,i) => <details key={i}><summary>{e.kind} Â· {new Date(e.created).toLocaleString()}</summary><pre>{JSON.stringify(e.detail,null,2)}</pre></details>)}</section>}
      </>}
    </>}
  </>
}
