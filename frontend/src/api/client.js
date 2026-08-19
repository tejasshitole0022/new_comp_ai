import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Handle 401 globally
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('access_token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ─── Auth ──────────────────────────────────────────────────────────────────

export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (email, password) => {
    const form = new URLSearchParams()
    form.append('username', email)
    form.append('password', password)
    return api.post('/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
  },
  me: () => api.get('/auth/me'),
}

// ─── Analysis ──────────────────────────────────────────────────────────────

export const analysisAPI = {
  run: (url) => api.post('/analysis/run', { url }),
  getReport: (reportId) => api.get(`/analysis/report/${reportId}`),
  listReports: () => api.get('/analysis/reports'),
}

// ─── Reports ───────────────────────────────────────────────────────────────

export const reportsAPI = {
  list: () => api.get('/reports/'),
  get: (id) => api.get(`/reports/${id}`),
  delete: (id) => api.delete(`/reports/${id}`),
}

// ─── Chat ──────────────────────────────────────────────────────────────────

export const chatAPI = {
  send: (reportId, question) => api.post('/chat/', { report_id: reportId, question }),
  getHistory: (reportId) => api.get(`/chat/${reportId}/history`),
  clearHistory: (reportId) => api.delete(`/chat/${reportId}/history`),
}

export default api
