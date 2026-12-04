import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { ConfigProvider } from 'antd'
import viVN from 'antd/locale/vi_VN'

// Auth Context
import { AuthProvider, useAuth } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'

// Layouts
import AdminLayout from './layouts/AdminLayout'
import ReceptionistLayout from './layouts/ReceptionistLayout'
import DoctorLayout from './layouts/DoctorLayout'
import PatientLayout from './layouts/PatientLayout'

// Auth Pages
import Login from './pages/auth/Login'
import Register from './pages/auth/Register'

// Admin Pages
import AdminDashboard from './pages/admin/Dashboard'
import Accounts from './pages/admin/Accounts'
import Doctors from './pages/admin/Doctors'
import Staff from './pages/admin/Staff'
import Patients from './pages/admin/Patients'
import Services from './pages/admin/Services'
import Statistics from './pages/admin/Statistics'
import Payroll from './pages/admin/Payroll'
import AdminExaminationHistory from './pages/admin/ExaminationHistory'
import Profile from './pages/common/Profile'

// Receptionist Pages
import ReceptionistDashboard from './pages/receptionist/Dashboard'
import ReceptionistAppointments from './pages/receptionist/Appointments'
import ReceptionistAttendance from './pages/receptionist/Attendance'
import ReceptionistReception from './pages/receptionist/Reception'
import ReceptionistInvoices from './pages/receptionist/Invoices'

// Doctor Pages
import DoctorDashboard from './pages/doctor/Dashboard'
import DoctorSchedule from './pages/doctor/Schedule'
import DoctorPatients from './pages/doctor/Patients'
import DoctorExamination from './pages/doctor/Examination'
import DoctorExaminationHistory from './pages/doctor/ExaminationHistory'

// Patient Pages
import PatientDashboard from './pages/patient/Dashboard'
import PatientBooking from './pages/patient/Booking'
import PatientAppointments from './pages/patient/Appointments'
import PatientMedicalRecords from './pages/patient/MedicalRecords'

function HomePageRoute() {
  const { user, loading } = useAuth()
  if (!loading && user) {
    if (user.role === 'admin') return <Navigate to="/admin/dashboard" replace />
    if (user.role === 'receptionist') return <Navigate to="/receptionist/dashboard" replace />
    if (user.role === 'doctor') return <Navigate to="/doctor/dashboard" replace />
  }
  return <PatientLayout />
}

export default function App() {
  return (
    <ConfigProvider
      locale={viVN}
      theme={{
        token: {
          colorPrimary: '#1890ff',
          borderRadius: 8,
          fontFamily: "'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
        }
      }}
    >
      <AuthProvider>
        <BrowserRouter>
          <Toaster position="top-right" toastOptions={{ duration: 3000 }} />
          <Routes>
            {/* Root & Public Clinic Home Routes */}
            <Route path="/" element={<HomePageRoute />}>
              <Route index element={<PatientDashboard />} />
            </Route>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />

            {/* Admin Routes */}
            <Route
              path="/admin"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AdminLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/admin/dashboard" replace />} />
              <Route path="dashboard" element={<AdminDashboard />} />
              <Route path="accounts" element={<Accounts />} />
              <Route path="doctors" element={<Doctors />} />
              <Route path="staff" element={<Staff />} />
              <Route path="patients" element={<Patients />} />
              <Route path="examination-history" element={<AdminExaminationHistory />} />
              <Route path="services" element={<Services />} />
              <Route path="payroll" element={<Payroll />} />
              <Route path="statistics" element={<Statistics />} />
              <Route path="profile" element={<Profile />} />
            </Route>

            {/* Receptionist Routes */}
            <Route
              path="/receptionist"
              element={
                <ProtectedRoute allowedRoles={['receptionist', 'admin']}>
                  <ReceptionistLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/receptionist/dashboard" replace />} />
              <Route path="dashboard" element={<ReceptionistDashboard />} />
              <Route path="appointments" element={<ReceptionistAppointments />} />
              <Route path="attendance" element={<ReceptionistAttendance />} />
              <Route path="reception" element={<ReceptionistReception />} />
              <Route path="invoices" element={<ReceptionistInvoices />} />
              <Route path="profile" element={<Profile />} />
            </Route>

            {/* Doctor Routes */}
            <Route
              path="/doctor"
              element={
                <ProtectedRoute allowedRoles={['doctor', 'admin']}>
                  <DoctorLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/doctor/dashboard" replace />} />
              <Route path="dashboard" element={<DoctorDashboard />} />
              <Route path="schedule" element={<DoctorSchedule />} />
              <Route path="patients" element={<DoctorPatients />} />
              <Route path="examination" element={<DoctorExamination />} />
              <Route path="history" element={<DoctorExaminationHistory />} />
              <Route path="profile" element={<Profile />} />
            </Route>

            {/* Patient & Public Clinic Portal Routes */}
            <Route path="/patient" element={<PatientLayout />}>
              <Route index element={<Navigate to="/patient/dashboard" replace />} />
              {/* Trang chủ phòng khám công khai cho tất cả mọi người */}
              <Route path="dashboard" element={<PatientDashboard />} />

              {/* Các trang nghiệp vụ cá nhân cần đăng nhập tài khoản bệnh nhân */}
              <Route
                path="booking"
                element={
                  <ProtectedRoute allowedRoles={['patient', 'admin']}>
                    <PatientBooking />
                  </ProtectedRoute>
                }
              />
              <Route
                path="appointments"
                element={
                  <ProtectedRoute allowedRoles={['patient', 'admin']}>
                    <PatientAppointments />
                  </ProtectedRoute>
                }
              />
              <Route
                path="records"
                element={
                  <ProtectedRoute allowedRoles={['patient', 'admin']}>
                    <PatientMedicalRecords />
                  </ProtectedRoute>
                }
              />
              <Route
                path="profile"
                element={
                  <ProtectedRoute allowedRoles={['patient', 'admin']}>
                    <Profile />
                  </ProtectedRoute>
                }
              />
            </Route>

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ConfigProvider>
  )
}
