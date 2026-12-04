import { useState, useEffect } from 'react'
import {
  Card, Table, Button, DatePicker, Radio, Input, Tag, Space,
  Typography, Popconfirm, Modal, Row, Col, Statistic, Divider, Spin, Alert
} from 'antd'
import {
  CalendarOutlined, DeleteOutlined, ReloadOutlined,
  TeamOutlined, MedicineBoxOutlined, ClockCircleOutlined, UserOutlined,
  SaveOutlined, SunOutlined, CloudOutlined, CheckCircleOutlined,
  SafetyCertificateOutlined, WarningOutlined
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { getMySchedules, createSchedule, deleteSchedule, reportScheduleLeave } from '../../api/schedules'
import { useAuth } from '../../context/AuthContext'
import { formatDate, STATUS_COLORS, STATUS_LABELS } from '../../utils/helpers'
import dayjs from 'dayjs'
import toast from 'react-hot-toast'

const { Title, Text } = Typography
const { TextArea } = Input

export default function DoctorSchedule() {
  const { user } = useAuth()
  const [schedules, setSchedules] = useState([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [selectedDate, setSelectedDate] = useState(dayjs())
  const [session, setSession] = useState('full')
  const [note, setNote] = useState('')
  const [nowTime, setNowTime] = useState(dayjs())

  const [selectedSchedule, setSelectedSchedule] = useState(null)
  const [patientModalOpen, setPatientModalOpen] = useState(false)
  const [leaveModalOpen, setLeaveModalOpen] = useState(false)
  const [leaveTarget, setLeaveTarget] = useState(null)
  const [leaveReason, setLeaveReason] = useState('')
  const [submittingLeave, setSubmittingLeave] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    fetchSchedules()
  }, [])

  // Đồng hồ thời gian thực hiện tại
  useEffect(() => {
    const timer = setInterval(() => setNowTime(dayjs()), 1000)
    return () => clearInterval(timer)
  }, [])

  // Đồng bộ form bên trái khi đổi ngày hoặc khi tải xong danh sách ca trực
  const selectedDateStr = selectedDate.format('YYYY-MM-DD')
  const currentDaySchedule = schedules.find(s => s.date === selectedDateStr)

  useEffect(() => {
    if (currentDaySchedule) {
      setSession(currentDaySchedule.session || 'full')
      setNote(currentDaySchedule.note || '')
    } else {
      setSession('full')
      setNote('')
    }
  }, [selectedDateStr, schedules.length, currentDaySchedule?.id, currentDaySchedule?.session, currentDaySchedule?.status])

  const fetchSchedules = async () => {
    setLoading(true)
    try {
      const res = await getMySchedules()
      setSchedules(res.data.results || res.data || [])
    } catch {
      toast.error('Không thể tải lịch làm việc.')
    } finally {
      setLoading(false)
    }
  }

  const handleSaveSchedule = async () => {
    setSubmitting(true)
    try {
      const payload = {
        date: selectedDate.format('YYYY-MM-DD'),
        session: session,
        note: note || ''
      }
      await createSchedule(payload)
      toast.success(`Đã lưu ca làm việc cho ngày ${selectedDate.format('DD/MM/YYYY')} thành công!`)
      await fetchSchedules()
    } catch (err) {
      const data = err.response?.data
      let msg = 'Lỗi khi lưu ca làm việc.'
      if (data) {
        if (typeof data === 'string') msg = data
        else if (data.detail) msg = data.detail
        else if (data.date) msg = Array.isArray(data.date) ? data.date[0] : data.date
        else if (data.non_field_errors) msg = data.non_field_errors[0]
      }
      toast.error(msg)
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (id) => {
    try {
      await deleteSchedule(id)
      toast.success('Đã hủy đăng ký ca làm việc!')
      fetchSchedules()
    } catch {
      toast.error('Không thể hủy ca làm này.')
    }
  }

  const handleOpenLeaveModal = (schedule) => {
    setLeaveTarget(schedule)
    setLeaveReason('Bác sĩ có việc đột xuất, nhờ Lễ tân điều phối chuyển bệnh nhân sang bác sĩ trực cùng ca')
    setLeaveModalOpen(true)
  }

  const handleConfirmReportLeave = async () => {
    if (!leaveTarget?.id) return
    setSubmittingLeave(true)
    try {
      await reportScheduleLeave(leaveTarget.id, { note: leaveReason })
      toast.success('Đã báo nghỉ đột xuất! Lễ tân sẽ nhận thông báo để chuyển bệnh nhân sang bác sĩ trực cùng ca.')
      setLeaveModalOpen(false)
      fetchSchedules()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không thể báo nghỉ ca trực.')
    } finally {
      setSubmittingLeave(false)
    }
  }

  const handleViewPatients = (schedule) => {
    setSelectedSchedule(schedule)
    setPatientModalOpen(true)
  }

  // Thống kê nhanh
  const todayStr = dayjs().format('YYYY-MM-DD')
  const todaySchedule = schedules.find(s => s.date === todayStr && s.status !== 'cancelled')
  const totalPatientsToday = todaySchedule ? (todaySchedule.patient_count || 0) : 0
  const totalUpcomingPatients = schedules
    .filter(s => s.date >= todayStr)
    .reduce((sum, s) => sum + (s.patient_count || 0), 0)

  const columns = [
    {
      title: 'Ngày làm việc',
      dataIndex: 'date',
      key: 'date',
      render: (d) => {
        const isToday = d === todayStr
        return (
          <Space direction="vertical" size={2}>
            <Text strong style={{ color: '#003a8c' }}>
              <CalendarOutlined style={{ marginRight: 6 }} />
              {formatDate(d)} {isToday && <Tag color="blue">Hôm nay</Tag>}
            </Text>
            <span style={{ fontSize: 12, color: '#888' }}>{dayjs(d).format('dddd')}</span>
          </Space>
        )
      }
    },
    {
      title: 'Ca làm việc đã chọn',
      dataIndex: 'session',
      key: 'session',
      render: (s) => {
        if (s === 'morning') return <Tag color="orange" icon={<SunOutlined />} style={{ fontSize: 13 }}>Ca Sáng (08:00 - 12:00)</Tag>
        if (s === 'afternoon') return <Tag color="blue" icon={<CloudOutlined />} style={{ fontSize: 13 }}>Ca Chiều (13:00 - 17:00)</Tag>
        return <Tag color="green" icon={<CheckCircleOutlined />} style={{ fontSize: 13 }}>Cả Ngày (08:00 - 17:00)</Tag>
      }
    },
    {
      title: 'Bệnh nhân đăng ký (Tối đa 10 BN/ca)',
      key: 'patients_registered',
      render: (_, r) => {
        const total = r.patient_count || 0
        const mCount = r.morning_count || 0
        const aCount = r.afternoon_count || 0

        return (
          <Space direction="vertical" size={4}>
            <Space size={6}>
              {r.session === 'morning' && (
                <Tag color={mCount >= 10 ? 'red' : mCount > 0 ? 'orange' : 'default'}>
                  Sáng: <strong>{mCount}/10 BN</strong>
                </Tag>
              )}
              {r.session === 'afternoon' && (
                <Tag color={aCount >= 10 ? 'red' : aCount > 0 ? 'blue' : 'default'}>
                  Chiều: <strong>{aCount}/10 BN</strong>
                </Tag>
              )}
              {r.session === 'full' && (
                <>
                  <Tag color={mCount >= 10 ? 'red' : mCount > 0 ? 'orange' : 'default'}>
                    Sáng: <strong>{mCount}/10</strong>
                  </Tag>
                  <Tag color={aCount >= 10 ? 'red' : aCount > 0 ? 'blue' : 'default'}>
                    Chiều: <strong>{aCount}/10</strong>
                  </Tag>
                </>
              )}
            </Space>
            <Button
              type="link"
              size="small"
              icon={<TeamOutlined />}
              onClick={() => handleViewPatients(r)}
              style={{ padding: 0, fontWeight: 600, color: total > 0 ? '#1677ff' : '#888' }}
            >
              {total > 0 ? `Xem chi tiết ${total} bệnh nhân` : 'Chưa có bệnh nhân'}
            </Button>
          </Space>
        )
      }
    },
    {
      title: 'Trạng thái ca trực',
      dataIndex: 'status',
      key: 'status',
      render: (st) => {
        if (st === 'approved') return <Tag color="green">Đã duyệt</Tag>
        if (st === 'cancelled') return <Tag color="red" icon={<WarningOutlined />}>Đã báo nghỉ</Tag>
        if (st === 'modified') return <Tag color="purple">Admin điều chỉnh</Tag>
        return <Tag color="cyan">Đang trực</Tag>
      }
    },
    {
      title: 'Ghi chú',
      dataIndex: 'note',
      key: 'note',
      render: (n) => n || <span style={{ color: '#bbb' }}>Không có</span>
    },
    {
      title: 'Thao tác',
      key: 'action',
      render: (_, r) => (
        <Space size={6} wrap>
          <Button
            type="primary"
            size="small"
            icon={<TeamOutlined />}
            onClick={() => handleViewPatients(r)}
          >
            Chi tiết
          </Button>
          {r.status !== 'cancelled' && r.patient_count > 0 && (
            <Button
              size="small"
              danger
              icon={<WarningOutlined />}
              onClick={() => handleOpenLeaveModal(r)}
            >
              Báo nghỉ
            </Button>
          )}
          {r.patient_count === 0 && (
            <Popconfirm title="Hủy đăng ký ca làm việc này?" onConfirm={() => handleDelete(r.id)}>
              <Button size="small" danger icon={<DeleteOutlined />}>Hủy ca</Button>
            </Popconfirm>
          )}
        </Space>
      )
    }
  ]

  const patientColumns = [
    {
      title: 'Mã hẹn',
      dataIndex: 'id',
      key: 'id',
      render: (id) => <strong style={{ color: '#003a8c' }}>#{id}</strong>
    },
    {
      title: 'Bệnh nhân',
      key: 'patient',
      render: (_, p) => (
        <div>
          <Text strong>{p.patient_name}</Text>
          <div style={{ fontSize: 12, color: '#888' }}>SĐT: {p.phone || 'Chưa cập nhật'}</div>
        </div>
      )
    },
    {
      title: 'Dịch vụ yêu cầu',
      dataIndex: 'service_name',
      key: 'service_name',
      render: (s) => <Tag color="cyan">{s}</Tag>
    },
    {
      title: 'Ca khám',
      dataIndex: 'session',
      key: 'session',
      render: (s) => s === 'morning' ? <Tag color="orange">Sáng (8h-12h)</Tag> : <Tag color="blue">Chiều (13h-17h)</Tag>
    },
    {
      title: 'Trạng thái',
      key: 'status',
      render: (_, p) => <Tag color={STATUS_COLORS[p.status]}>{STATUS_LABELS[p.status] || p.status_display}</Tag>
    },
    {
      title: 'Hành động',
      key: 'action',
      render: (_, p) => (
        <Button
          type="primary"
          size="small"
          icon={<MedicineBoxOutlined />}
          onClick={() => {
            setPatientModalOpen(false)
            navigate('/doctor/examination')
          }}
          style={{ background: '#003a8c' }}
        >
          {p.status === 'completed' ? 'Xem bệnh án' : 'Vào khám'}
        </Button>
      )
    }
  ]

  return (
    <div style={{ maxWidth: 1080, margin: '0 auto', paddingBottom: 40 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <Title level={3} style={{ margin: 0, color: '#003a8c' }}>
            ĐĂNG KÝ & CHẤM CA LÀM VIỆC BÁC SĨ
          </Title>
          <Text type="secondary">
            Đồng bộ thời gian thực hiện tại — Chỉ cần chọn ca làm việc và bấm Lưu để hệ thống mở khung giờ 30 phút & tính công
          </Text>
        </div>
        <Tag color="blue" style={{ fontSize: 13, padding: '6px 14px', borderRadius: 8, fontWeight: 600 }}>
          <ClockCircleOutlined style={{ marginRight: 6 }} />
          Thời gian hiện tại: {nowTime.format('HH:mm:ss — DD/MM/YYYY')}
        </Tag>
      </div>

      <Alert
        message="Hướng dẫn chọn ca làm việc nhanh:"
        description="Hệ thống tự động xác định ngày hiện tại. Bác sĩ chỉ cần chọn Ca Sáng (08:00 - 12:00), Ca Chiều (13:00 - 17:00) hoặc Cả Ngày (08:00 - 17:00) rồi bấm Lưu ca làm việc. Nếu có việc đột xuất trong ngày đã có bệnh nhân đặt hẹn, vui lòng bấm 'Báo nghỉ đột xuất' hoặc đổi ca để Lễ tân điều phối chuyển bệnh nhân sang bác sĩ trực cùng ca."
        type="info"
        showIcon
        icon={<SafetyCertificateOutlined />}
        style={{ marginBottom: 20, borderRadius: 10 }}
      />

      {/* Thẻ thống kê nhanh */}
      <Row gutter={16} style={{ marginBottom: 20 }}>
        <Col xs={24} sm={8}>
          <Card style={{ borderRadius: 12, background: 'linear-gradient(135deg, #e6f7ff 0%, #ffffff 100%)', border: '1px solid #91caff' }}>
            <Statistic
              title={<span style={{ fontWeight: 600, color: '#003a8c' }}>Ca trực hôm nay</span>}
              value={todaySchedule ? (todaySchedule.session === 'morning' ? 'Ca Sáng' : todaySchedule.session === 'afternoon' ? 'Ca Chiều' : 'Cả Ngày') : 'Chưa chọn ca'}
              prefix={<CalendarOutlined style={{ color: '#1677ff' }} />}
              valueStyle={{ fontSize: 20, color: '#003a8c', fontWeight: 700 }}
            />
            <div style={{ marginTop: 6, fontSize: 12, color: '#666' }}>
              Ngày hôm nay: <strong>{dayjs().format('DD/MM/YYYY')}</strong>
            </div>
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card style={{ borderRadius: 12, background: 'linear-gradient(135deg, #f6ffed 0%, #ffffff 100%)', border: '1px solid #b7eb8f' }}>
            <Statistic
              title={<span style={{ fontWeight: 600, color: '#135200' }}>Bệnh nhân hôm nay</span>}
              value={totalPatientsToday}
              suffix="/ 20 tối đa"
              prefix={<TeamOutlined style={{ color: '#52c41a' }} />}
              valueStyle={{ fontSize: 22, color: '#52c41a', fontWeight: 700 }}
            />
            <div style={{ marginTop: 6, fontSize: 12, color: '#666' }}>
              {todaySchedule ? (
                <span>Sáng: <strong>{todaySchedule.morning_count || 0}/10</strong> | Chiều: <strong>{todaySchedule.afternoon_count || 0}/10</strong></span>
              ) : 'Hãy chọn ca bên dưới và bấm Lưu'}
            </div>
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card style={{ borderRadius: 12, background: 'linear-gradient(135deg, #fff7e6 0%, #ffffff 100%)', border: '1px solid #ffd591' }}>
            <Statistic
              title={<span style={{ fontWeight: 600, color: '#873800' }}>Lịch hẹn sắp tới</span>}
              value={totalUpcomingPatients}
              prefix={<UserOutlined style={{ color: '#fa8c16' }} />}
              valueStyle={{ fontSize: 22, color: '#d46b08', fontWeight: 700 }}
            />
            <div style={{ marginTop: 6, fontSize: 12, color: '#666' }}>
              Đồng bộ trực tiếp với Cổng đặt lịch 30p
            </div>
          </Card>
        </Col>
      </Row>

      {/* KHỐI 2 CỘT ĐỒNG BỘ VỚI LỄ TÂN */}
      <Row gutter={[20, 20]}>
        <Col xs={24} md={12}>
          <Card
            title={
              <Space>
                <ClockCircleOutlined style={{ color: '#003a8c' }} />
                <span>Chọn ca làm việc trực tiếp</span>
              </Space>
            }
            style={{ borderRadius: 12, boxShadow: '0 2px 10px rgba(0,0,0,0.05)', height: '100%' }}
          >
            {loading && schedules.length === 0 ? (
              <div style={{ textAlign: 'center', padding: 40 }}><Spin /></div>
            ) : (
              <div>
                <div style={{ marginBottom: 18 }}>
                  <label style={{ display: 'block', fontWeight: 600, marginBottom: 8 }}>
                    1. Ngày làm việc (Mặc định thời gian thực hôm nay):
                  </label>
                  <Space style={{ width: '100%' }} direction="vertical" size={6}>
                    <DatePicker
                      value={selectedDate}
                      onChange={(d) => setSelectedDate(d || dayjs())}
                      format="DD/MM/YYYY"
                      allowClear={false}
                      size="large"
                      style={{ width: '100%' }}
                      disabledDate={(current) => current && current < dayjs().startOf('day')}
                    />
                    <Space size={8}>
                      <Button size="small" onClick={() => setSelectedDate(dayjs())}>Hôm nay</Button>
                      <Button size="small" onClick={() => setSelectedDate(dayjs().add(1, 'day'))}>Ngày mai</Button>
                    </Space>
                  </Space>
                </div>

                <div style={{ marginBottom: 20 }}>
                  <label style={{ display: 'block', fontWeight: 600, marginBottom: 10 }}>
                    2. Chọn ca làm việc trong ngày:
                  </label>
                  <Radio.Group
                    value={session}
                    onChange={(e) => setSession(e.target.value)}
                    size="large"
                    style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 10 }}
                  >
                    <Radio.Button
                      value="morning"
                      style={{
                        height: 52,
                        display: 'flex',
                        alignItems: 'center',
                        borderRadius: 8,
                        fontWeight: session === 'morning' ? 700 : 500
                      }}
                    >
                      <SunOutlined style={{ marginRight: 8, color: '#fa8c16', fontSize: 16 }} />
                      Ca Sáng (08:00 - 12:00) — [ 1 buổi | Tối đa 10 BN ]
                    </Radio.Button>

                    <Radio.Button
                      value="afternoon"
                      style={{
                        height: 52,
                        display: 'flex',
                        alignItems: 'center',
                        borderRadius: 8,
                        fontWeight: session === 'afternoon' ? 700 : 500
                      }}
                    >
                      <CloudOutlined style={{ marginRight: 8, color: '#1890ff', fontSize: 16 }} />
                      Ca Chiều (13:00 - 17:00) — [ 1 buổi | Tối đa 10 BN ]
                    </Radio.Button>

                    <Radio.Button
                      value="full"
                      style={{
                        height: 52,
                        display: 'flex',
                        alignItems: 'center',
                        borderRadius: 8,
                        fontWeight: session === 'full' ? 700 : 500
                      }}
                    >
                      <CheckCircleOutlined style={{ marginRight: 8, color: '#52c41a', fontSize: 16 }} />
                      Cả Ngày (08:00 - 17:00) — [ 2 buổi | Tối đa 20 BN ]
                    </Radio.Button>
                  </Radio.Group>
                </div>

                <div style={{ marginBottom: 22 }}>
                  <label style={{ display: 'block', fontWeight: 600, marginBottom: 8 }}>
                    3. Ghi chú ca trực (tùy chọn):
                  </label>
                  <TextArea
                    rows={2}
                    placeholder="Ví dụ: Trực khám chuyên khoa chỉnh nha, tiểu phẫu..."
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                  />
                </div>

                <Button
                  type="primary"
                  size="large"
                  block
                  icon={<SaveOutlined />}
                  loading={submitting}
                  onClick={handleSaveSchedule}
                  style={{
                    background: '#003a8c',
                    borderColor: '#003a8c',
                    height: 48,
                    borderRadius: 8,
                    fontWeight: 700,
                    fontSize: 15
                  }}
                >
                  Lưu ca làm việc
                </Button>
              </div>
            )}
          </Card>
        </Col>

        <Col xs={24} md={12}>
          <Card
            title={
              <Space>
                <UserOutlined style={{ color: '#003a8c' }} />
                <span>Trạng thái ca trực của bạn</span>
              </Space>
            }
            style={{ borderRadius: 12, boxShadow: '0 2px 10px rgba(0,0,0,0.05)', height: '100%' }}
          >
            <div style={{ background: '#f8fafc', padding: 18, borderRadius: 10, border: '1px solid #e2e8f0', marginBottom: 20 }}>
              <div style={{ fontSize: 13, color: '#64748b' }}>Bác sĩ đang đăng nhập:</div>
              <div style={{ fontSize: 16, fontWeight: 700, color: '#003a8c', marginTop: 2 }}>
                BS. {user?.first_name} {user?.last_name || user?.username}
              </div>
              <div style={{ fontSize: 12, color: '#888', marginTop: 2 }}>
                Mã nhân sự: #{user?.id} | SĐT: {user?.phone || 'Chưa cập nhật'}
              </div>
            </div>

            <Divider style={{ margin: '14px 0' }}>Trạng thái ngày {selectedDate.format('DD/MM/YYYY')}</Divider>

            {currentDaySchedule ? (
              currentDaySchedule.status === 'cancelled' ? (
                <div style={{ background: '#fff1f0', border: '1px solid #ffa39e', padding: 16, borderRadius: 10 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#cf1322', fontWeight: 700, fontSize: 15 }}>
                    <WarningOutlined style={{ fontSize: 18 }} />
                    ĐÃ BÁO NGHỈ ĐỘT XUẤT
                  </div>
                  <p style={{ margin: '8px 0 4px', fontSize: 13 }}>
                    Lý do: <em>{currentDaySchedule.note || 'Bác sĩ nghỉ đột xuất'}</em>
                  </p>
                  <p style={{ margin: '4px 0 12px', fontSize: 12, color: '#555' }}>
                    Nếu muốn đi làm lại, hãy chọn lại ca làm việc ở khung bên trái và bấm <strong>Lưu ca làm việc</strong>.
                  </p>
                </div>
              ) : (
                <div style={{ background: '#f6ffed', border: '1px solid #b7eb8f', padding: 16, borderRadius: 10 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#389e0d', fontWeight: 700, fontSize: 15 }}>
                    <CheckCircleOutlined style={{ fontSize: 18 }} />
                    ĐÃ LƯU CA LÀM VIỆC THÀNH CÔNG
                  </div>
                  <p style={{ margin: '8px 0 4px', fontSize: 14 }}>
                    Ca trực: <strong>{currentDaySchedule.session_display || (currentDaySchedule.session === 'full' ? 'Cả ngày (8h-17h)' : currentDaySchedule.session === 'morning' ? 'Ca Sáng (8h-12h)' : 'Ca Chiều (13h-17h)')}</strong>
                  </p>
                  <p style={{ margin: '4px 0', fontSize: 13, color: '#555' }}>
                    Bệnh nhân đã đặt: <strong>{currentDaySchedule.patient_count || 0}</strong> (Sáng: {currentDaySchedule.morning_count || 0}/10 | Chiều: {currentDaySchedule.afternoon_count || 0}/10)
                  </p>
                  {currentDaySchedule.note && (
                    <p style={{ margin: '4px 0', fontSize: 12, color: '#666' }}>
                      Ghi chú: <em>"{currentDaySchedule.note}"</em>
                    </p>
                  )}
                  <Space style={{ marginTop: 12 }} wrap>
                    <Button
                      size="small"
                      type="primary"
                      icon={<TeamOutlined />}
                      onClick={() => handleViewPatients(currentDaySchedule)}
                    >
                      Xem BN đã đặt ({currentDaySchedule.patient_count || 0})
                    </Button>
                    <Button
                      size="small"
                      danger
                      icon={<WarningOutlined />}
                      onClick={() => handleOpenLeaveModal(currentDaySchedule)}
                    >
                      Báo nghỉ đột xuất
                    </Button>
                  </Space>
                </div>
              )
            ) : (
              <div style={{ background: '#fffbe6', border: '1px solid #ffe58f', padding: 16, borderRadius: 10, textAlign: 'center' }}>
                <ClockCircleOutlined style={{ fontSize: 24, color: '#faad14', marginBottom: 6 }} />
                <div style={{ fontWeight: 600, color: '#d46b08' }}>
                  Chưa chọn ca làm việc cho ngày {selectedDate.format('DD/MM/YYYY')}
                </div>
                <div style={{ fontSize: 12, color: '#8c8c8c', marginTop: 4 }}>
                  Bác sĩ chỉ cần chọn Ca Sáng / Ca Chiều / Cả Ngày bên trái rồi bấm <strong>"Lưu ca làm việc"</strong>.
                </div>
              </div>
            )}
          </Card>
        </Col>
      </Row>

      {/* BẢNG LỊCH SỬ CA LÀM VIỆC */}
      <Card
        title={
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Space>
              <CalendarOutlined style={{ color: '#003a8c' }} />
              <span>Danh sách ca trực đã lưu & Bệnh nhân theo ca</span>
            </Space>
            <Button size="small" icon={<ReloadOutlined />} onClick={fetchSchedules}>
              Làm mới
            </Button>
          </div>
        }
        style={{ marginTop: 24, borderRadius: 12, boxShadow: '0 2px 8px rgba(0,0,0,0.04)' }}
      >
        <Table
          columns={columns}
          dataSource={schedules}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 8 }}
          locale={{ emptyText: 'Bạn chưa lưu ca làm việc nào.' }}
        />
      </Card>

      {/* Modal báo nghỉ đột xuất */}
      <Modal
        title={`Báo nghỉ đột xuất — Ngày ${leaveTarget ? formatDate(leaveTarget.date) : ''}`}
        open={leaveModalOpen}
        onCancel={() => setLeaveModalOpen(false)}
        footer={[
          <Button key="cancel" onClick={() => setLeaveModalOpen(false)}>Đóng</Button>,
          <Button
            key="submit"
            type="primary"
            danger
            loading={submittingLeave}
            onClick={handleConfirmReportLeave}
          >
            Xác nhận báo nghỉ
          </Button>
        ]}
      >
        <Alert
          type="warning"
          showIcon
          message="Lưu ý điều phối bệnh nhân"
          description={`Ca trực này hiện có ${leaveTarget?.patient_count || 0} bệnh nhân đã đặt lịch. Sau khi báo nghỉ, bộ phận Lễ tân sẽ thấy cảnh báo để chuyển các bệnh nhân này sang bác sĩ khác đang trực cùng ca ngày hôm đó.`}
          style={{ marginBottom: 14 }}
        />
        <label style={{ display: 'block', fontWeight: 600, marginBottom: 6 }}>Lý do nghỉ / Ghi chú bàn giao cho Lễ tân:</label>
        <TextArea rows={3} value={leaveReason} onChange={(e) => setLeaveReason(e.target.value)} />
      </Modal>

      {/* Modal chi tiết danh sách bệnh nhân đã đăng ký của ca trực */}
      <Modal
        title={
          <div>
            <span style={{ color: '#003a8c', fontSize: 16 }}>
              DANH SÁCH BỆNH NHÂN ĐĂNG KÝ — NGÀY {selectedSchedule ? formatDate(selectedSchedule.date) : ''}
            </span>
            <div style={{ fontSize: 13, color: '#666', marginTop: 4, fontWeight: 'normal' }}>
              Ca làm việc:{' '}
              {selectedSchedule?.session === 'morning' ? 'Buổi Sáng (8h-12h)' : selectedSchedule?.session === 'afternoon' ? 'Buổi Chiều (13h-17h)' : 'Cả Ngày (8h-17h)'}
              {' '}| Tổng số: <strong>{selectedSchedule?.patient_count || 0} bệnh nhân</strong>
            </div>
          </div>
        }
        open={patientModalOpen}
        onCancel={() => setPatientModalOpen(false)}
        width={920}
        footer={[
          <Button key="close" onClick={() => setPatientModalOpen(false)}>
            Đóng
          </Button>,
          <Button
            key="exam"
            type="primary"
            icon={<MedicineBoxOutlined />}
            onClick={() => {
              setPatientModalOpen(false)
              navigate('/doctor/examination')
            }}
            style={{ background: '#003a8c' }}
          >
            Chuyển đến Phòng khám bệnh
          </Button>
        ]}
      >
        <Table
          columns={patientColumns}
          dataSource={selectedSchedule?.patients_summary || []}
          rowKey="id"
          pagination={{ pageSize: 6 }}
          locale={{ emptyText: 'Chưa có bệnh nhân nào đặt lịch cho ca làm việc này.' }}
        />
      </Modal>
    </div>
  )
}
