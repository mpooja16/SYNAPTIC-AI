import { useEffect, useState } from 'react'
import { api } from './api'
import { StudyWorkbench } from './StudyWorkbench'

type Scenario = { id: string; description: string }
type Experiment = {
  description: string
  nodes: { name: string; parents: string[] }[]
  exact_interventional: number[]
  exact_effect: number
  observational_association: number
  sample_observational_association: number | null
  randomized_estimate: number
  observational_group_counts: number[]
  scope: string
}
const points = (n: number | null) => n === null ? 'Unavailable' : (n * 100).toFixed(2) + ' pp'

export function CausalExperiments() {
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [scenario, setScenario] = useState('confounded')
  const [samples, setSamples] = useState(5000)
  const [seed, setSeed] = useState(42)
  const [result, setResult] = useState<Experiment | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    let active = true
    api<Scenario[]>('/causal/experiments').then(data => { if (active) setScenarios(data) })
      .catch((e: Error) => { if (active) setError(e.message) })
    return () => { active = false }
  }, [])
  async function run() {
    setBusy(true); setError(''); setResult(null)
    try { setResult(await api<Experiment>('/causal/experiment', { scenario, samples, seed })) }
    catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  return <><section className="panel form">
    <h2>Causal experiments</h2>
    <p>Compare observational associations with interventions in a specified synthetic causal model.</p>
    <form onSubmit={e => { e.preventDefault(); void run() }}>
      <label>Scenario<select aria-label="Scenario" value={scenario} onChange={e => { setScenario(e.target.value); setResult(null) }}>
        {scenarios.map(s => <option key={s.id} value={s.id}>{s.description}</option>)}
      </select></label>
      <label>Samples per intervention arm<input type="number" min={100} max={50000} required value={samples} onChange={e => setSamples(Number(e.target.value))}/></label>
      <label>Random seed<input type="number" min={0} max={2147483647} required value={seed} onChange={e => setSeed(Number(e.target.value))}/></label>
      <button className="primary" disabled={busy || !scenarios.length}>{busy ? 'Running...' : 'Run experiment'}</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {result && <section aria-label="Experiment results">
      <h3>Experiment results</h3>
      <p>{result.description}</p>
      <p>Exact delay probability without review {(result.exact_interventional[0] * 100).toFixed(2)}%</p>
      <p>Exact delay probability with review {(result.exact_interventional[1] * 100).toFixed(2)}%</p>
      {([
        ['Exact intervention effect', result.exact_effect],
        ['Population observational association', result.observational_association],
        ['Sample observational association', result.sample_observational_association],
        ['Randomized estimate', result.randomized_estimate],
      ] as const).map(([label, value]) => <p key={label}>{label} <strong>{points(value)}</strong></p>)}
      <p>Observed group sizes {result.observational_group_counts.join(' / ')}</p>
      <h3>Model structure</h3>
      {result.nodes.map(n => <p key={n.name}>{n.name} {n.parents.length ? '← ' + n.parents.join(', ') : '(root)'}</p>)}
      <p>{result.scope}</p>
    </section>}
  </section><StudyWorkbench/></>
}
