import { useEffect, useState } from 'react'
import { api } from './api'

type Node = { name: string; parents: string[]; probabilities: Record<string, number> }
type Config = { hypothesis: string; nodes: Node[]; treatment: string; outcome: string; baseline: number; intervention: number; samples: number; seed: number }
type Study = { id: string; created: string; request: Config; result: { exact_risks: number[]; simulated_risks: number[]; exact_difference: number; simulated_difference: number; assumption: string; evidence_type: string } }
const initial: Config = {
  hypothesis: 'Review changes the probability of delay',
  treatment: 'review', outcome: 'delay', baseline: 0, intervention: 1, samples: 5000, seed: 42,
  nodes: [
    { name: 'review', parents: [], probabilities: { '': .5 } },
    { name: 'delay', parents: ['review'], probabilities: { '0': .1, '1': .3 } },
  ],
}

function Graph({ nodes }: { nodes: Node[] }) {
  const positions = new Map(nodes.map((n, i) => [n.name, { x: i % 2 ? 285 : 125, y: 32 + i * 68 }]))
  return <svg role="img" aria-label="Causal model graph" viewBox={`0 0 410 ${nodes.length * 68 + 12}`} style={{width: '100%', maxWidth: 520}}>
    <defs><marker id="study-arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6 Z" fill="#82e9d6"/></marker></defs>
    {nodes.flatMap(n => n.parents.map(p => {
      const a = positions.get(p), b = positions.get(n.name)
      return a && b ? <line key={p + ':' + n.name} x1={a.x} y1={a.y + 17} x2={b.x} y2={b.y - 18} stroke="#82e9d6" strokeWidth="2" markerEnd="url(#study-arrow)"/> : null
    }))}
    {nodes.map(n => { const p = positions.get(n.name)!; return <g key={n.name}>
      <rect x={p.x - 95} y={p.y - 17} width="190" height="34" rx="7" fill="#203448" stroke="#59dbc0"/>
      <text x={p.x} y={p.y + 5} textAnchor="middle" fill="#e2e8f2" fontSize="14">{n.name.length > 23 ? n.name.slice(0, 22) + '…' : n.name}</text>
    </g> })}
  </svg>
}

export function StudyWorkbench() {
  const [config, setConfig] = useState(JSON.stringify(initial, null, 2))
  const [history, setHistory] = useState<Study[]>([])
  const [selected, setSelected] = useState<Study | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    let active = true
    api<Study[]>('/causal/studies').then(h => { if (active) setHistory(h) })
      .catch((e: Error) => { if (active) setError(e.message) })
    return () => { active = false }
  }, [])
  async function run() {
    setBusy(true); setError('')
    try {
      const study = await api<Study>('/causal/studies', JSON.parse(config), 120000)
      setHistory(h => [study, ...h]); setSelected(study)
    } catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  return <section className="panel form">
    <h2>Saved causal studies</h2>
    <p>Define a hypothesis and binary causal model. Results are saved with their assumptions and seed.</p>
    <form onSubmit={e => { e.preventDefault(); void run() }}>
      <label>Study configuration<textarea className="code" value={config} onChange={e => setConfig(e.target.value)}/></label>
      <button className="primary" disabled={busy}>{busy ? 'Running...' : 'Run and save study'}</button>
    </form>
    {error && <p role="alert">{error}</p>}
    <label>Study history<select value={selected?.id ?? ''} onChange={e => setSelected(history.find(h => h.id === e.target.value) ?? null)}>
      <option value="">Select a study</option>{history.map(h => <option key={h.id} value={h.id}>{h.request.hypothesis} · {new Date(h.created).toLocaleString()}</option>)}
    </select></label>
    {selected && <section>
      <h3>{selected.request.hypothesis}</h3>
      <p>Baseline risk {(selected.result.exact_risks[0] * 100).toFixed(2)}% · Intervention risk {(selected.result.exact_risks[1] * 100).toFixed(2)}%</p>
      <p>Exact difference {(selected.result.exact_difference * 100).toFixed(2)} pp · Simulated difference {(selected.result.simulated_difference * 100).toFixed(2)} pp</p>
      <p>{selected.result.assumption}</p>
      <Graph nodes={selected.request.nodes}/>
      <p><a href={'/api/causal/studies/' + selected.id + '/export'} download>Export study JSON</a></p>
    </section>}
  </section>
}
