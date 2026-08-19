import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { reportsAPI } from '../api/client'
import { useAuth } from '../context/AuthContext'

function StatusBadge({ status }) {
  const colors = {
    done: 'bg-green-900 text-green-300',
    generating: 'bg-yellow-900 text-yellow-300',
    queued: 'bg-blue-900 text-blue-300',
    failed: 'bg-red-900 text-red-300',
  }
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${colors[status] || 'bg-gray-800 text-gray-400'}`}>
      {status}
    </span>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    reportsAPI.list()
      .then(res => setReports(res.data))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  const handleDelete = async (id) => {
    if (!confirm('Delete this report and all associated data?')) return
    await reportsAPI.delete(id)
    setReports(prev => prev.filter(r => r.id !== id))
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-10">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">
            Welcome, {user?.username} 👋
          </h1>
          <p className="text-gray-400 mt-1">Your competitor intelligence reports</p>
        </div>
        <Link to="/analyze" className="btn-primary">
          + New Analysis
        </Link>
      </div>

      {/* Reports grid */}
      {loading ? (
        <p className="text-gray-500">Loading reports...</p>
      ) : reports.length === 0 ? (
        <div className="card text-center py-20">
          <div className="text-5xl mb-4">🔍</div>
          <h2 className="text-xl font-semibold text-white mb-2">No reports yet</h2>
          <p className="text-gray-400 mb-6">Enter a company URL to discover and analyse competitors.</p>
          <Link to="/analyze" className="btn-primary inline-block">
            Start Your First Analysis
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {reports.map(report => (
            <div key={report.id} className="card hover:border-gray-700 transition-colors">
              <div className="flex items-start justify-between mb-3">
                <StatusBadge status={report.status} />
                <button
                  onClick={() => handleDelete(report.id)}
                  className="text-gray-600 hover:text-red-400 text-xs transition-colors"
                >
                  Delete
                </button>
              </div>
              <h3 className="text-white font-semibold text-sm truncate mb-1">
                {report.source_url}
              </h3>
              <p className="text-gray-500 text-xs mb-4">
                {report.competitors?.length || 0} competitors · {new Date(report.created_at).toLocaleDateString()}
              </p>
              <div className="flex gap-2">
                {report.status === 'done' && (
                  <>
                    <Link
                      to={`/report/${report.id}`}
                      className="flex-1 text-center text-xs bg-gray-800 hover:bg-gray-700 text-white py-2 rounded-lg transition-colors"
                    >
                      View Report
                    </Link>
                    <Link
                      to={`/chat/${report.id}`}
                      className="flex-1 text-center text-xs bg-brand-500 hover:bg-brand-600 text-white py-2 rounded-lg transition-colors"
                    >
                      Chat
                    </Link>
                  </>
                )}
                {report.status !== 'done' && (
                  <Link
                    to={`/report/${report.id}`}
                    className="flex-1 text-center text-xs bg-gray-800 hover:bg-gray-700 text-white py-2 rounded-lg transition-colors"
                  >
                    Check Status
                  </Link>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
