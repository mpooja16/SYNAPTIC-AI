import { useEffect, useState } from 'react'
import { api } from './api'
import { BenchmarkManager } from './BenchmarkManager'

type LanguageReport = {
  results: Record<string, { previous: { accuracy: number }; profile: { accuracy: number; coverage: number } }>
}

function LanguageResults({ report }: { report: LanguageReport }) {
  return <table>
    <caption>MASSIVE held-out language identification</caption>
    <thead><tr><th scope="col">Locale</th><th scope="col">Previous accuracy</th>
      <th scope="col">Profile accuracy</th><th scope="col">Coverage</th></tr></thead>
    <tbody>{Object.entries(report.results).map(([locale, result]) => <tr key={locale}>
      <th scope="row">{locale}</th>
      {[result.previous.accuracy, result.profile.accuracy, result.profile.coverage]
        .map((value, index) => <td key={index}>{(100 * value).toFixed(1)}%</td>)}
    </tr>)}</tbody>
  </table>
}

export function BenchmarkPanel() {
  const [reports, setReports] = useState<Record<string, unknown>>({})
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    api<Record<string, unknown>>('/research/benchmarks').then(r => { if (active) setReports(r) })
      .catch((e: Error) => { if (active) setError(e.message) })
    return () => { active = false }
  }, [])
  return <><section className="panel">
    <h2>Research benchmarks</h2>
    <p>Corpus evaluations and experimental and observational study comparisons.</p>
    {error && <p role="alert">{error}</p>}
    {!Object.keys(reports).length && <p>No reports available.</p>}
    {reports.language_profiles != null && <LanguageResults report={reports.language_profiles as LanguageReport}/>}
    {Object.entries(reports).map(([name, data]) => <details key={name}>
      <summary>{name}</summary><pre>{JSON.stringify(data, null, 2)}</pre>
    </details>)}
  </section><BenchmarkManager/></>
}
