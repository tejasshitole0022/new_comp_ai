import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { analysisAPI } from '../api/client'

export default function AnalyzePage() {
  const navigate = useNavigate()
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!url.trim()) return
    setError('')
    setLoading(true)

    try {
      const res = await analysisAPI.run(url.trim())
      navigate(`/report/${res.data.report_id}`)
    } catch (err) {
      setError(err.response?.data?.detail || 'Analysis failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-4 py-20">
      <div className="text-center mb-12">
        <div className="text-6xl mb-6">🔬</div>
        <h1 className="text-4xl font-bold text-white mb-3">Analyse Competitors</h1>
        <p className="text-gray-400 text-lg">
          Enter any company website URL. Our AI will discover competitors,
          scrape their content, and generate a full intelligence report.
        </p>
      </div>

      <div className="card">
        {error && (
          <div className="bg-red-950 border border-red-800 text-red-300 text-sm rounded-xl px-4 py-3 mb-6">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-sm text-gray-400 mb-2 block font-medium">
              Company Website URL
            </label>
            <input
              type="url"
              className="input text-base"
              placeholder="https://stripe.com"
              value={url}
              onChange={e => setUrl(e.target.value)}
              required
              disabled={loading}
            />
            <p className="text-gray-600 text-xs mt-1.5">
              Example: https://stripe.com, https://notion.so, https://github.com
            </p>
          </div>

          <button
            type="submit"
            className="btn-primary w-full text-base py-3"
            disabled={loading}
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                Analysing... (this may take 1–2 minutes)
              </span>
            ) : (
              '⚡ Run Analysis'
            )}
          </button>
        </form>

        {loading && (
          <div className="mt-6 space-y-2">
            {['Discovering competitors', 'Scraping websites', 'Generating embeddings', 'Creating report'].map((step, i) => (
              <div key={i} className="flex items-center gap-3 text-sm text-gray-500">
                <svg className="animate-spin h-3 w-3 text-brand-500" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                {step}...
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
