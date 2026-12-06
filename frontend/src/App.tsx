import { useEffect, useState } from 'react'
import { exportQuestions, getQuestions, getStats, validateQuestion, type VisualQuestion } from './api'

export default function App() {
  const [questions, setQuestions] = useState<VisualQuestion[]>([])
  const [stats, setStats] = useState({ total: 0, validated: 0, invalid: 0, by_type: [] as Array<{ question_type: string; count: number }> })
  const [error, setError] = useState('')

  async function load() {
    try {
      const [questionData, statsData] = await Promise.all([getQuestions(), getStats()])
      setQuestions(questionData.questions)
      setStats(statsData)
      setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load questions')
    }
  }

  useEffect(() => { void load() }, [])

  return (
    <main className="min-h-screen bg-[#020b2d] px-5 py-8 text-[#f5f7fa]">
      <header className="mx-auto max-w-7xl">
        <p className="text-sm uppercase text-cyan-300">Visuforge AI • Phase 04</p>
        <h1 className="mt-2 text-3xl font-semibold">Visual Question Factory</h1>
      </header>

      {error && <p className="mx-auto mt-6 max-w-7xl border border-red-400 p-3">{error}</p>}

      <section className="mx-auto mt-6 grid max-w-7xl grid-cols-2 gap-3 md:grid-cols-4">
        {[['Questions', stats.total], ['Validated', stats.validated], ['Invalid', stats.invalid], ['Types', stats.by_type.length]].map(([label, value]) => (
          <article key={String(label)} className="rounded-lg border border-cyan-950 bg-[#07163a] p-4">
            <p className="text-sm text-slate-300">{String(label)}</p><p className="mt-2 text-2xl font-semibold">{String(value)}</p>
          </article>
        ))}
      </section>

      <section className="mx-auto mt-6 max-w-7xl rounded-lg border border-cyan-950 bg-[#07163a]">
        <div className="flex items-center justify-between border-b border-cyan-950 p-4">
          <h2 className="font-semibold">Question Evidence</h2>
          <div className="flex gap-2">
            <button className="rounded border border-cyan-400 px-3 py-2 text-sm" onClick={() => void exportQuestions('json')}>Export JSON</button>
            <button className="rounded bg-cyan-400 px-3 py-2 text-sm font-semibold text-[#020b2d]" onClick={() => void exportQuestions('zip')}>Export ZIP</button>
          </div>
        </div>
        <div className="divide-y divide-cyan-950">
          {questions.map(question => (
            <article key={question.id} className="grid gap-3 p-4 md:grid-cols-[1fr_220px]">
              <div>
                <p className="text-xs text-cyan-300">{question.question_type} • {question.difficulty}</p>
                <p className="mt-1 font-medium">{question.question_text}</p>
                <p className="mt-2 text-sm text-slate-300">Reference answer: {question.reference_answer}</p>
              </div>
              <button className="h-10 rounded border border-cyan-400 text-sm" onClick={() => void validateQuestion(question.id).then(load)}>Validate</button>
            </article>
          ))}
        </div>
      </section>
    </main>
  )
}
