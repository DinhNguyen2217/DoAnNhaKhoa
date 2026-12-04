import { useEffect, useState } from 'react'
import { Modal, Alert, Select, Input, Button, Tag, Space, Spin, Typography, Empty } from 'antd'
import { SwapOutlined, ClockCircleOutlined, UserSwitchOutlined, CheckCircleOutlined } from '@ant-design/icons'
import { getAvailableDoctorsForReassign, reassignAppointmentDoctor } from '../api/appointments'
import { formatDate } from '../utils/helpers'
import toast from 'react-hot-toast'

const { Text } = Typography
const { Option } = Select
const { TextArea } = Input

export default function ReassignDoctorModal({ open, appointment, onClose, onSuccess }) {
  const [loadingDoctors, setLoadingDoctors] = useState(false)
  const [candidates, setCandidates] = useState([])
  const [selectedDoctorId, setSelectedDoctorId] = useState(null)
  const [reason, setReason] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!open || !appointment?.id) return
    setSelectedDoctorId(null)
    setReason(
      appointment.leave_warning_note
        ? `${appointment.leave_warning_note} — Bệnh nhân đồng ý chuyển bác sĩ đang trực cùng ca`
        : 'Bác sĩ ban đầu có việc đột xuất, bệnh nhân đồng ý chuyển sang bác sĩ khác đang trực cùng ca'
    )
    fetchCandidates(appointment.id)
  }, [open, appointment?.id])

  const fetchCandidates = async (appointmentId) => {
    setLoadingDoctors(true)
    try {
      const res = await getAvailableDoctorsForReassign(appointmentId)
      const docs = res.data?.doctors || []
      setCandidates(docs)
      const firstAvailable = docs.find((d) => d.can_assign)
      if (firstAvailable) setSelectedDoctorId(firstAvailable.doctor_id)
    } catch {
      toast.error('Không thể tải danh sách bác sĩ đang trực cùng ca.')
    } finally {
      setLoadingDoctors(false)
    }
  }

  const handleConfirm = async () => {
    if (!selectedDoctorId) {
      toast.error('Vui lòng chọn bác sĩ thay thế đang trực ca.')
      return
    }
    setSubmitting(true)
    try {
      await reassignAppointmentDoctor(appointment.id, {
        doctor_id: selectedDoctorId,
        reason,
      })
      toast.success('Đã chuyển bệnh nhân sang bác sĩ trực cùng ca thành công!')
      onSuccess?.()
      onClose?.()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể chuyển bác sĩ cho lịch hẹn này.')
    } finally {
      setSubmitting(false)
    }
  }

  const patientName =
    appointment?.patient_info?.full_name ||
    `${appointment?.patient_info?.user?.first_name || ''} ${appointment?.patient_info?.user?.last_name || ''}`.trim() ||
    'Bệnh nhân'
  const currentDocName =
    `${appointment?.doctor_info?.user?.first_name || ''} ${appointment?.doctor_info?.user?.last_name || ''}`.trim() ||
    appointment?.doctor_info?.user?.username ||
    'Bác sĩ'

  return (
    <Modal
      title={
        <Space>
          <UserSwitchOutlined style={{ color: '#0958d9', fontSize: 18 }} />
          <span style={{ color: '#003366' }}>
            ĐIỀU PHỐI CHUYỂN BÁC SĨ KHÁM CÙNG CA — HẸN #{appointment?.id}
          </span>
        </Space>
      }
      open={open}
      onCancel={onClose}
      width={620}
      footer={[
        <Button key="cancel" onClick={onClose}>
          Đóng
        </Button>,
        <Button
          key="submit"
          type="primary"
          icon={<SwapOutlined />}
          loading={submitting}
          disabled={!selectedDoctorId || loadingDoctors}
          onClick={handleConfirm}
          style={{ background: '#0958d9' }}
        >
          Xác nhận chuyển bác sĩ
        </Button>,
      ]}
    >
      {appointment && (
        <div style={{ paddingTop: 6 }}>
          <Alert
            type={appointment.needs_doctor_reassignment ? 'warning' : 'info'}
            showIcon
            message={
              appointment.needs_doctor_reassignment
                ? `Cảnh báo: BS. ${currentDocName} (${appointment.leave_warning_note || 'bận đột xuất'})`
                : 'Chuyển bệnh nhân sang bác sĩ khác đang trực cùng ca'
            }
            description="Hệ thống chỉ liệt kê các bác sĩ có đăng ký ca trực hợp lệ vào đúng ngày và buổi khám của bệnh nhân để đảm bảo không trùng khung giờ 30 phút."
            style={{ marginBottom: 16 }}
          />

          <div style={{ background: '#f8fafc', padding: 14, borderRadius: 10, border: '1px solid #e2e8f0', marginBottom: 16, fontSize: 13 }}>
            <div style={{ marginBottom: 4 }}>
              Bệnh nhân: <strong style={{ color: '#003366' }}>{patientName}</strong> — Dịch vụ: <strong>{appointment.service_info?.name || 'Khám nha khoa'}</strong>
            </div>
            <div style={{ marginBottom: 4 }}>
              Thời gian: <strong>{formatDate(appointment.appointment_date)}</strong> |{' '}
              <Tag color={appointment.session === 'morning' ? 'orange' : 'blue'}>
                {appointment.session === 'morning' ? 'Ca Sáng (8h-12h)' : 'Ca Chiều (13h-17h)'}
              </Tag>
              {appointment.time_slot && (
                <Tag color="geekblue" icon={<ClockCircleOutlined />} style={{ fontWeight: 700 }}>
                  {appointment.time_slot}
                </Tag>
              )}
            </div>
            <div>
              Bác sĩ ban đầu: <Tag color="red">BS. {currentDocName}</Tag>
            </div>
          </div>

          <div style={{ marginBottom: 16 }}>
            <label style={{ display: 'block', fontWeight: 600, marginBottom: 8 }}>
              Chọn Bác sĩ thay thế đang trực ca ngày {formatDate(appointment.appointment_date)}:
            </label>
            {loadingDoctors ? (
              <div style={{ textAlign: 'center', padding: 20 }}>
                <Spin tip="Đang kiểm tra bác sĩ trực cùng ca..." />
              </div>
            ) : candidates.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="Hiện chưa có bác sĩ nào khác đăng ký ca trực cùng buổi ngày hôm đó."
              />
            ) : (
              <Select
                size="large"
                style={{ width: '100%' }}
                placeholder="-- Chọn bác sĩ đang trực cùng ca --"
                value={selectedDoctorId}
                onChange={setSelectedDoctorId}
              >
                {candidates.map((d) => (
                  <Option key={d.doctor_id} value={d.doctor_id} disabled={!d.can_assign}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                      <span>
                        <strong>BS. {d.doctor_name}</strong> ({d.specialty}) — {d.schedule_session_display}
                      </span>
                      <Space size={4}>
                        <Tag color="blue">{d.session_patient_count}/{d.max_patients_per_session} BN</Tag>
                        {d.can_assign ? (
                          <Tag color="green" icon={<CheckCircleOutlined />}>Trống giờ</Tag>
                        ) : (
                          <Tag color="red">{d.is_slot_free ? 'Đủ bệnh nhân' : 'Kín khung giờ này'}</Tag>
                        )}
                      </Space>
                    </div>
                  </Option>
                ))}
              </Select>
            )}
          </div>

          <div>
            <label style={{ display: 'block', fontWeight: 600, marginBottom: 6 }}>
              Lý do điều phối / Ghi chú xác nhận của bệnh nhân:
            </label>
            <TextArea
              rows={2}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Ví dụ: BS cũ bận đột xuất buổi sáng, bệnh nhân đồng ý chuyển sang BS trực cùng ca"
            />
          </div>
        </div>
      )}
    </Modal>
  )
}
