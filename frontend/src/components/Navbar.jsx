import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <nav className="fixed top-0 inset-x-0 z-50 bg-gray-950 border-b border-gray-800 h-16">
      <div className="max-w-7xl mx-auto px-4 h-full flex items-center justify-between">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2 text-white font-bold text-lg">
          <span className="text-brand-500 text-2xl">⚡</span>
          <span>CompAI</span>
        </Link>

        {user ? (
          <div className="flex items-center gap-4">
            <Link to="/" className="text-gray-400 hover:text-white text-sm transition-colors">
              Dashboard
            </Link>
            <Link to="/analyze" className="text-gray-400 hover:text-white text-sm transition-colors">
              New Analysis
            </Link>
            <span className="text-gray-500 text-sm">|</span>
            <span className="text-gray-400 text-sm">{user.email}</span>
            <button
              onClick={handleLogout}
              className="text-sm text-gray-400 hover:text-red-400 transition-colors"
            >
              Logout
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-3">
            <Link to="/login" className="text-gray-400 hover:text-white text-sm transition-colors">
              Login
            </Link>
            <Link to="/register" className="btn-primary text-sm">
              Get Started
            </Link>
          </div>
        )}
      </div>
    </nav>
  )
}
