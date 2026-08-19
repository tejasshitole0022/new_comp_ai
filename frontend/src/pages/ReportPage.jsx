import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { reportsAPI } from '../api/client'

// ─── Helpers ─────────────────────────────────────────────────────────────────

function getDomain(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

function getFaviconUrl(url) {
  try {
    const { protocol, hostname } = new URL(url)
    return `https://www.google.com/s2/favicons?domain=${protocol}//${hostname}&sz=32`
  } catch {
    return null
  }
}

function getCompanyName(url) {
  const domain = getDomain(url)
  return domain.split('.')[0].charAt(0).toUpperCase() + domain.split('.')[0].slice(1)
}

// ─── Status Badge ────────────────────────────────────────────────────────────

function StatusBadge({ status }) {
  const map = {
    done:       { bg: 'bg-green-900/40 border-green-700',  text: 'text-green-400',  dot: 'bg-green-400',  label: 'Complete' },
    generating: { bg: 'bg-yellow-900/40 border-yellow-700', text: 'text-yellow-400', dot: 'bg-yellow-400 animate-pulse', label: 'Generating' },
    queued:     { bg: 'bg-blue-900/40 border-blue-700',    text: 'text-blue-400',   dot: 'bg-blue-400',   label: 'Queued' },
    failed:     { bg: 'bg-red-900/40 border-red-700',      text: 'text-red-400',    dot: 'bg-red-400',    label: 'Failed' },
  }
  const s = map[status] || { bg: 'bg-gray-800 border-gray-700', text: 'text-gray-400', dot: 'bg-gray-400', label: status }
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full border ${s.bg} ${s.text}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${s.dot}`} />
      {s.label}
    </span>
  )
}

// ─── Competitor Card ─────────────────────────────────────────────────────────

function CompetitorCard({ url }) {
  const [imgError, setImgError] = useState(false)
  const favicon = getFaviconUrl(url)
  const name = getCompanyName(url)
  const domain = getDomain(url)

  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="group flex items-center gap-3 bg-gray-800/60 hover:bg-gray-700/80 border border-gray-700 hover:border-brand-600 rounded-xl px-4 py-3 transition-all duration-200"
    >
      {/* Favicon */}
      <div className="w-8 h-8 rounded-lg bg-gray-700 flex items-center justify-center flex-shrink-0 overflow-hidden">
        {favicon && !imgError ? (
          <img
            src={favicon}
            alt={name}
            className="w-5 h-5 object-contain"
            onError={() => setImgError(true)}
          />
        ) : (
          <span className="text-sm font-bold text-brand-400">{name[0]}</span>
        )}
      </div>

      {/* Name + domain */}
      <div className="flex-1 min-w-0">
        <div className="text-sm font-semibold text-white group-hover:text-brand-400 transition-colors truncate">
          {name}
        </div>
        <div className="text-xs text-gray-500 truncate">{domain}</div>
      </div>

      {/* External link icon */}
      <svg className="w-3.5 h-3.5 text-gray-600 group-hover:text-brand-400 flex-shrink-0 transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
      </svg>
    </a>
  )
}

// ─── Markdown Components ──────────────────────────────────────────────────────

const mdComponents = {
  h1: ({ children }) => (
    <h1 className="text-2xl font-bold text-white mt-8 mb-4 pb-3 border-b border-gray-700 first:mt-0">
      {children}
    </h1>
  ),
  h2: ({ children }) => (
    <h2 className="text-xl font-bold text-white mt-7 mb-3 flex items-center gap-2">
      <span className="w-1 h-5 bg-brand-500 rounded-full inline-block" />
      {children}
    </h2>
  ),
  h3: ({ children }) => (
    <h3 className="text-base font-semibold text-brand-300 mt-5 mb-2">{children}</h3>
  ),
  p: ({ children }) => (
    <p className="text-gray-300 leading-7 mb-4">{children}</p>
  ),
  ul: ({ children }) => (
    <ul className="space-y-1.5 mb-4 ml-1">{children}</ul>
  ),
  ol: ({ children }) => (
    <ol className="space-y-1.5 mb-4 ml-1 list-decimal list-inside">{children}</ol>
  ),
  li: ({ children }) => (
    <li className="text-gray-300 flex items-start gap-2">
      <span className="mt-2 w-1.5 h-1.5 rounded-full bg-brand-500 flex-shrink-0" />
      <span className="leading-7">{children}</span>
    </li>
  ),
  strong: ({ children }) => (
    <strong className="text-white font-semibold">{children}</strong>
  ),
  em: ({ children }) => (
    <em className="text-gray-200 italic">{children}</em>
  ),
  blockquote: ({ children }) => (
    <blockquote className="border-l-4 border-brand-500 bg-brand-950/20 pl-4 pr-3 py-2 rounded-r-lg my-4 text-gray-300 italic">
      {children}
    </blockquote>
  ),
  code: ({ inline, children }) =>
    inline ? (
      <code className="bg-gray-800 text-brand-300 px-1.5 py-0.5 rounded text-sm font-mono">
        {children}
      </code>
    ) : (
      <pre className="bg-gray-900 border border-gray-700 rounded-xl p-4 overflow-x-auto my-4">
        <code className="text-sm text-gray-300 font-mono">{children}</code>
      </pre>
    ),
  table: ({ children }) => (
    <div className="overflow-x-auto my-6 rounded-xl border border-gray-700">
      <table className="w-full text-sm">{children}</table>
    </div>
  ),
  thead: ({ children }) => (
    <thead className="bg-gray-800">{children}</thead>
  ),
  th: ({ children }) => (
    <th className="text-left text-white font-semibold px-4 py-3 border-b border-gray-700">{children}</th>
  ),
  td: ({ children }) => (
    <td className="text-gray-300 px-4 py-3 border-b border-gray-800">{children}</td>
  ),
  tr: ({ children }) => (
    <tr className="hover:bg-gray-800/50 transition-colors">{children}</tr>
  ),
  hr: () => <hr className="border-gray-700 my-6" />,
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noopener noreferrer" className="text-brand-400 hover:text-brand-300 underline underline-offset-2 transition-colors">
      {children}
    </a>
  ),
}

// ─── Generating Skeleton ──────────────────────────────────────────────────────

function GeneratingSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      {[...Array(4)].map((_, i) => (
        <div key={i} className="space-y-3">
          <div className="h-5 bg-gray-700 rounded w-1/3" />
          <div className="h-3 bg-gray-800 rounded w-full" />
          <div className="h-3 bg-gray-800 rounded w-5/6" />
          <div className="h-3 bg-gray-800 rounded w-4/6" />
        </div>
      ))}
    </div>
  )
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function ReportPage() {
  const { id } = useParams()
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchReport = () => {
      reportsAPI.get(id)
        .then(res => {
          setReport(res.data)
          if (res.data.status === 'generating' || res.data.status === 'queued') {
            setTimeout(fetchReport, 4000)
          }
        })
        .catch(console.error)
        .finally(() => setLoading(false))
    }
    fetchReport()
  }, [id])

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="flex items-center gap-3 text-gray-400">
        <svg className="animate-spin h-5 w-5 text-brand-500" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
        Loading report...
      </div>
    </div>
  )

  if (!report) return (
    <div className="max-w-4xl mx-auto px-4 py-10 text-gray-400 text-center">
      Report not found.
    </div>
  )

  const domain = getDomain(report.source_url)

  return (
    <div className="max-w-5xl mx-auto px-4 py-10">

      {/* ── Header ── */}
      <div className="mb-8">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-4">
            {/* Source favicon */}
            <div className="w-12 h-12 rounded-xl bg-gray-800 border border-gray-700 flex items-center justify-center overflow-hidden flex-shrink-0">
              <img
                src={getFaviconUrl(report.source_url)}
                alt={domain}
                className="w-7 h-7 object-contain"
                onError={e => { e.target.style.display = 'none' }}
              />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white leading-tight">{domain}</h1>
              <a
                href={report.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-gray-500 hover:text-brand-400 transition-colors break-all"
              >
                {report.source_url}
              </a>
            </div>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            <StatusBadge status={report.status} />
            {report.status === 'done' && (
              <Link to={`/chat/${id}`} className="btn-primary text-sm py-2 px-4 flex items-center gap-2">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
                Chat with Data
              </Link>
            )}
          </div>
        </div>

        {/* Meta row */}
        <div className="flex items-center gap-4 mt-4 text-xs text-gray-500 flex-wrap">
          <span className="flex items-center gap-1.5">
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
            {report.competitors?.length || 0} competitors found
          </span>
          <span className="flex items-center gap-1.5">
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            {new Date(report.created_at).toLocaleString()}
          </span>
        </div>
      </div>

      {/* ── Competitors ── */}
      {report.competitors?.length > 0 && (
        <div className="bg-gray-900/60 border border-gray-700 rounded-2xl p-5 mb-6">
          <div className="flex items-center gap-2 mb-4">
            <svg className="w-4 h-4 text-brand-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
            </svg>
            <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
              Discovered Competitors
            </h2>
            <span className="ml-auto bg-brand-900/50 text-brand-400 text-xs font-medium px-2 py-0.5 rounded-full border border-brand-800">
              {report.competitors.length}
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {report.competitors.map(url => (
              <CompetitorCard key={url} url={url} />
            ))}
          </div>
        </div>
      )}

      {/* ── Report body ── */}
      {report.status === 'done' && report.report_markdown ? (
        <div className="bg-gray-900/60 border border-gray-700 rounded-2xl p-6 md:p-8">
          <div className="flex items-center gap-2 mb-6 pb-4 border-b border-gray-800">
            <svg className="w-4 h-4 text-brand-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
              Intelligence Report
            </h2>
          </div>
          <ReactMarkdown remarkPlugins={[remarkGfm]} components={mdComponents}>
            {report.report_markdown}
          </ReactMarkdown>
        </div>

      ) : report.status === 'failed' ? (
        <div className="bg-red-950/40 border border-red-800 rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-2">
            <svg className="w-5 h-5 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-red-400 font-semibold">Analysis Failed</p>
          </div>
          <p className="text-red-300 text-sm">{report.error || 'An unknown error occurred.'}</p>
        </div>

      ) : (
        <div className="bg-gray-900/60 border border-gray-700 rounded-2xl p-6 md:p-8">
          <div className="flex items-center gap-2 mb-6 pb-4 border-b border-gray-800">
            <svg className="w-4 h-4 text-yellow-400 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
              Generating Report
            </h2>
          </div>
          <GeneratingSkeleton />
          <p className="text-gray-500 text-sm text-center mt-6">This page updates automatically every few seconds…</p>
        </div>
      )}
    </div>
  )
}
