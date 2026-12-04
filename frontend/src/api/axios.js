import axios from 'axios'

const PUBLIC_PATHS = ['/', '/patient/dashboard', '/login', '/register']

const isPublicPath = (pathname) => PUBLIC_PATHS.includes(pathname)

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  if (config.data instanceof FormData) {
    delete config.headers['Content-Type']
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    const isRefreshUrl = originalRequest?.url?.includes('/auth/token/refresh/')

    if (error.response?.status === 401 && originalRequest && !originalRequest._retry && !isRefreshUrl) {
      originalRequest._retry = true
      const refreshToken = localStorage.getItem('refresh_token')
      if (refreshToken) {
        try {
          const res = await axios.post('/api/auth/token/refresh/', { refresh: refreshToken })
          localStorage.setItem('access_token', res.data.access)
          originalRequest.headers.Authorization = `Bearer ${res.data.access}`
          return api(originalRequest)
        } catch {
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
        }
      } else {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
      }

      // Nếu đang ở trang công khai (Trang chủ / Đăng nhập / Đăng ký), không ép chuyển về /login
      // và thử gọi lại API công khai (GET doctors, services...) không kèm token cũ
      if (isPublicPath(window.location.pathname)) {
        if (originalRequest.method === 'get' && !originalRequest.url?.includes('/auth/profile/')) {
          delete originalRequest.headers.Authorization
          return api(originalRequest)
        }
        return Promise.reject(error)
      }

      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default api
