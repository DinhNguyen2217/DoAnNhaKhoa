import { useEffect, useState } from 'react'
import {
  Row, Col, Card, Statistic, Table, Tag, Typography, Spin, Space,
  Button, Progress, Avatar, Badge, Divider, Empty
} from 'antd'
import {
  UserOutlined, MedicineBoxOutlined, CalendarOutlined,
  DollarCircleOutlined, CheckCircleOutlined, ClockCircleOutlined,
  ReloadOutlined, BarChartOutlined, TeamOutlined, RiseOutlined,
  FileTextOutlined, WalletOutlined
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import dayjs from 'dayjs'
import { getDashboardStats } from '../../api/stats'
import { formatMoney, formatDate, STATUS_COLORS, STATUS_LABELS } from '../../utils/helpers'
import toast from 'react-hot-toast'

const { Title, Text, Paragraph } = Typography

export default function AdminDashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    fetchStats()
  }, [])

  const fetchStats = async () => {
    setLoading(true)
    try {
      const res = await getDashboardStats()
      setData(res.data)
    } catch {
      toast.error('Không thể tải dữ liệu thống kê tổng quan.')
    } finally {
      setLoading(false)
    }
  }

  if (loading && !data) {
    return (
      <div style={{ textAlign: 'center', padding: 80 }}>
        <Spin size="large" />
        <div style={{ marginTop: 14, color: '#003366', fontWeight: 500 }}>
          Đang tải dữ liệu tổng quan phòng khám...
        </div>
      </div>
    )
  }

  const overview = data?.overview || {}
  const today = data?.today || {}
  const thisMonth = data?.this_month || {}
  const byStatus = data?.appointment_by_status || {}
  const todayDoctors = data?.today_doctors || []
  const recentAppointments = data?.recent_appointments || []

  const totalTodayActive = Math.max(1, (today.total || 0) - (today.cancelled || 0))
  const todayCompletionRate = today.total > 0 ? Math.round(((today.completed || 0) / totalTodayActive) * 100) : 0

  const columns = [
    {
      title: 'Mã hẹn',
      dataIndex: 'id',
      key: 'id',
      width: 85,
      render: (id) => <Text strong style={{ color: '#003366' }}>#{id}</Text>
    },
    {
      title: 'Bệnh nhân',
      key: 'patient',
      render: (_, r) => (
        <div>
          <Text strong style={{ color: '#111827' }}>{r.patient_name || 'Bệnh nhân'}</Text>
          {r.patient_phone && (
            <div style={{ fontSize: 12, color: '#64748b' }}>SĐT: {r.patient_phone}</div>
          )}
        </div>
      )
    },
    {
      title: 'Bác sĩ phụ trách',
      key: 'doctor',
      render: (_, r) => (
        <div>
          <Text strong style={{ color: '#0050b3' }}>BS. {r.doctor_name || 'Chuyên khoa'}</Text>
          {r.doctor_specialty && (
            <div style={{ fontSize: 11, color: '#64748b' }}>{r.doctor_specialty}</div>
          )}
        </div>
      )
    },
    {
      title: 'Dịch vụ',
      dataIndex: 'service_name',
      key: 'service_name',
      render: (s) => <Tag color="cyan">{s || 'Khám nha khoa'}</Tag>
    },
    {
      title: 'Thời gian (30p)',
      key: 'date',
      render: (_, r) => (
        <div>
          <div style={{ fontWeight: 600, color: '#003366' }}>{formatDate(r.appointment_date)}</div>
          <Space size={4} style={{ marginTop: 2 }}>
            <Tag color={r.session === 'morning' ? 'orange' : 'blue'}>
              {r.session === 'morning' ? 'Sáng' : 'Chiều'}
            </Tag>
            {r.time_slot && (
              <Tag color="geekblue" icon={<ClockCircleOutlined />} style={{ fontWeight: 600 }}>
                {r.time_slot}
              </Tag>
            )}
          </Space>
        </div>
      )
    },
    {
      title: 'Trạng thái',
      dataIndex: 'status',
      key: 'status',
      render: (st, r) => (
        <Tag color={STATUS_COLORS[st]}>
          {STATUS_LABELS[st] || r.status_display || st}
        </Tag>
      )
    }
  ]

  const statusSummaryItems = [
    { key: 'confirmed', label: 'Đã xác nhận', color: '#0891b2', bg: '#ecfeff', count: byStatus.confirmed || 0 },
    { key: 'checked_in', label: 'Đã đến quầy', color: '#16a34a', bg: '#f0fdf4', count: byStatus.checked_in || 0 },
    { key: 'in_progress', label: 'Đang khám', color: '#2563eb', bg: '#eff6ff', count: byStatus.in_progress || 0 },
    { key: 'completed', label: 'Đã hoàn thành', color: '#15803d', bg: '#dcfce7', count: byStatus.completed || 0 },
    { key: 'cancelled', label: 'Đã hủy', color: '#64748b', bg: '#f1f5f9', count: byStatus.cancelled || 0 },
    { key: 'no_show', label: 'Vắng mặt', color: '#dc2626', bg: '#fef2f2', count: byStatus.no_show || 0 },
  ]

  return (
    <div>
      {/* Header Banner */}
      <div style={{
        background: 'linear-gradient(135deg, #002752 0%, #0050b3 60%, #1890ff 100%)',
        color: '#fff',
        padding: '22px 28px',
        borderRadius: 14,
        marginBottom: 20,
        boxShadow: '0 6px 18px rgba(0, 51, 102, 0.16)'
      }}>
        <Row justify="space-between" align="middle" gutter={[16, 16]}>
          <Col xs={24} md={14}>
            <Title level={3} style={{ color: '#fff', margin: 0, fontWeight: 700 }}>
              TỔNG QUAN HOẠT ĐỘNG PHÒNG KHÁM NHA KHOA
            </Title>
            <Paragraph style={{ color: '#dbeafe', margin: '6px 0 0', fontSize: 14 }}>
              Cập nhật thời gian thực ngày <strong>{dayjs().format('DD/MM/YYYY')}</strong> — Toàn cảnh lịch hẹn, đội ngũ bác sĩ trực và doanh thu vận hành.
            </Paragraph>
          </Col>
          <Col xs={24} md={10} style={{ textAlign: 'right' }}>
            <Space wrap>
              <Button
                icon={<ReloadOutlined />}
                onClick={fetchStats}
                loading={loading}
                style={{ borderRadius: 8 }}
              >
                Làm mới
              </Button>
              <Button
                icon={<BarChartOutlined />}
                onClick={() => navigate('/admin/statistics')}
                style={{ background: '#52c41a', borderColor: '#52c41a', color: '#fff', fontWeight: 600, borderRadius: 8 }}
              >
                Biểu đồ doanh thu
              </Button>
              <Button
                icon={<WalletOutlined />}
                onClick={() => navigate('/admin/payroll')}
                ghost
                style={{ borderRadius: 8 }}
              >
                Bảng lương
              </Button>
            </Space>
          </Col>
        </Row>
      </div>

      {/* 4 Thẻ KPI hàng đầu */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card
            bordered={false}
            style={{
              borderRadius: 12,
              boxShadow: '0 3px 10px rgba(0,0,0,0.05)',
              borderTop: '4px solid #1890ff',
              background: 'linear-gradient(180deg, #f0f9ff 0%, #ffffff 45%)'
            }}
          >
            <Statistic
              title={<Text strong style={{ color: '#334155' }}>Tổng lượt khám</Text>}
              value={overview.total_appointments || 0}
              prefix={<CalendarOutlined style={{ color: '#1890ff', marginRight: 6 }} />}
              valueStyle={{ color: '#0369a1', fontWeight: 800, fontSize: 28 }}
              suffix={<span style={{ fontSize: 13, color: '#64748b' }}>lịch hẹn</span>}
            />
            <div style={{ marginTop: 8, fontSize: 12, color: '#64748b' }}>
              Trong tháng này: <strong style={{ color: '#0369a1' }}>{thisMonth.appointments || 0}</strong> lượt
            </div>
          </Card>
        </Col>

        <Col xs={24} sm={12} lg={6}>
          <Card
            bordered={false}
            style={{
              borderRadius: 12,
              boxShadow: '0 3px 10px rgba(0,0,0,0.05)',
              borderTop: '4px solid #52c41a',
              background: 'linear-gradient(180deg, #f0fdf4 0%, #ffffff 45%)'
            }}
          >
            <Statistic
              title={<Text strong style={{ color: '#334155' }}>Lịch hẹn hôm nay</Text>}
              value={today.total || 0}
              prefix={<ClockCircleOutlined style={{ color: '#52c41a', marginRight: 6 }} />}
              valueStyle={{ color: '#15803d', fontWeight: 800, fontSize: 28 }}
              suffix={<span style={{ fontSize: 13, color: '#64748b' }}>lượt</span>}
            />
            <div style={{ marginTop: 8, fontSize: 12, color: '#64748b' }}>
              Đã xong: <strong style={{ color: '#15803d' }}>{today.completed || 0}</strong> | Đợi khám: <strong style={{ color: '#d97706' }}>{(today.confirmed || 0) + (today.checked_in || 0)}</strong>
            </div>
          </Card>
        </Col>

        <Col xs={24} sm={12} lg={6}>
          <Card
            bordered={false}
            style={{
              borderRadius: 12,
              boxShadow: '0 3px 10px rgba(0,0,0,0.05)',
              borderTop: '4px solid #fa8c16',
              background: 'linear-gradient(180deg, #fff7ed 0%, #ffffff 45%)'
            }}
          >
            <Statistic
              title={<Text strong style={{ color: '#334155' }}>Tổng bệnh nhân & Bác sĩ</Text>}
              value={overview.total_patients || 0}
              prefix={<TeamOutlined style={{ color: '#fa8c16', marginRight: 6 }} />}
              valueStyle={{ color: '#c2410c', fontWeight: 800, fontSize: 28 }}
              suffix={<span style={{ fontSize: 13, color: '#64748b' }}>BN</span>}
            />
            <div style={{ marginTop: 8, fontSize: 12, color: '#64748b' }}>
              Bác sĩ hoạt động: <strong style={{ color: '#c2410c' }}>{overview.total_doctors || 0}</strong> | Dịch vụ: <strong>{overview.total_services || 0}</strong>
            </div>
          </Card>
        </Col>

        <Col xs={24} sm={12} lg={6}>
          <Card
            bordered={false}
            style={{
              borderRadius: 12,
              boxShadow: '0 3px 10px rgba(0,0,0,0.05)',
              borderTop: '4px solid #eb2f96',
              background: 'linear-gradient(180deg, #fdf2f8 0%, #ffffff 45%)'
            }}
          >
            <Statistic
              title={<Text strong style={{ color: '#334155' }}>Tổng doanh thu đã thu</Text>}
              value={formatMoney(overview.total_revenue || 0)}
              prefix={<RiseOutlined style={{ color: '#eb2f96', marginRight: 6 }} />}
              valueStyle={{ color: '#be185d', fontWeight: 800, fontSize: 24 }}
            />
            <div style={{ marginTop: 8, fontSize: 12, color: '#64748b' }}>
              Tháng này: <strong style={{ color: '#be185d' }}>{formatMoney(thisMonth.revenue || 0)}</strong>
            </div>
          </Card>
        </Col>
      </Row>

      {/* Hàng 2: Tiến độ hôm nay + Bác sĩ trực hôm nay */}
      <Row gutter={[16, 16]} style={{ marginTop: 20 }}>
        <Col xs={24} lg={12}>
          <Card
            title={
              <Space>
                <CheckCircleOutlined style={{ color: '#52c41a' }} />
                <span style={{ color: '#003366', fontWeight: 700 }}>
                  Tiến độ trong ngày & Trạng thái toàn hệ thống
                </span>
              </Space>
            }
            bordered={false}
            style={{ borderRadius: 12, height: '100%', boxShadow: '0 2px 10px rgba(0,0,0,0.05)' }}
          >
            <div style={{ background: '#f8fafc', padding: 16, borderRadius: 10, border: '1px solid #e2e8f0', marginBottom: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                <Text strong style={{ color: '#003366' }}>Tỷ lệ hoàn thành ca khám hôm nay</Text>
                <Tag color="green" style={{ fontWeight: 700 }}>{todayCompletionRate}%</Tag>
              </div>
              <Progress
                percent={todayCompletionRate}
                strokeColor={{ '0%': '#1890ff', '100%': '#52c41a' }}
                showInfo={false}
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#64748b', marginTop: 8 }}>
                <span>Doanh thu hôm nay: <strong style={{ color: '#16a34a' }}>{formatMoney(today.revenue || 0)}</strong></span>
                <span>HĐ chờ thu: <strong style={{ color: '#d97706' }}>{overview.pending_invoices_count || 0} ({formatMoney(overview.pending_invoices_amount || 0)})</strong></span>
              </div>
            </div>

            <div style={{ fontWeight: 600, color: '#334155', marginBottom: 10, fontSize: 13 }}>
              Phân bổ trạng thái tất cả lịch hẹn:
            </div>
            <Row gutter={[10, 10]}>
              {statusSummaryItems.map((item) => (
                <Col xs={12} sm={8} key={item.key}>
                  <div style={{
                    background: item.bg,
                    borderRadius: 8,
                    padding: '10px 12px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}>
                    <span style={{ fontSize: 12, color: '#334155', fontWeight: 500 }}>{item.label}</span>
                    <strong style={{ fontSize: 15, color: item.color }}>{item.count}</strong>
                  </div>
                </Col>
              ))}
            </Row>
          </Card>
        </Col>

        <Col xs={24} lg={12}>
          <Card
            title={
              <Space>
                <MedicineBoxOutlined style={{ color: '#1890ff' }} />
                <span style={{ color: '#003366', fontWeight: 700 }}>
                  Đội ngũ Bác sĩ trực hôm nay ({todayDoctors.length})
                </span>
              </Space>
            }
            extra={
              <Button size="small" type="link" onClick={() => navigate('/admin/doctors')}>
                Quản lý Bác sĩ
              </Button>
            }
            bordered={false}
            style={{ borderRadius: 12, height: '100%', boxShadow: '0 2px 10px rgba(0,0,0,0.05)' }}
          >
            {todayDoctors.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="Hôm nay chưa có bác sĩ nào đăng ký ca trực trên hệ thống"
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {todayDoctors.map((doc) => (
                  <div
                    key={doc.doctor_id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '10px 14px',
                      borderRadius: 10,
                      background: '#f8fafc',
                      border: '1px solid #e2e8f0'
                    }}
                  >
                    <Space size={12}>
                      <Avatar style={{ background: '#1890ff' }} icon={<UserOutlined />} />
                      <div>
                        <Text strong style={{ color: '#003366' }}>BS. {doc.doctor_name}</Text>
                        <div style={{ fontSize: 12, color: '#64748b' }}>{doc.specialty}</div>
                      </div>
                    </Space>
                    <Space>
                      <Tag color={doc.session === 'morning' ? 'orange' : doc.session === 'afternoon' ? 'blue' : 'green'}>
                        {doc.session_display}
                      </Tag>
                      <Tag color="geekblue">
                        {doc.completed_count}/{doc.patient_count} BN
                      </Tag>
                    </Space>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </Col>
      </Row>

      {/* Bảng lịch hẹn gần đây */}
      <Card
        title={
          <Space>
            <FileTextOutlined style={{ color: '#003366' }} />
            <span style={{ color: '#003366', fontWeight: 700 }}>Lịch hẹn gần đây nhất</span>
          </Space>
        }
        extra={
          <Button size="small" type="link" onClick={() => navigate('/admin/examination-history')}>
            Xem lịch sử khám bệnh
          </Button>
        }
        bordered={false}
        style={{ marginTop: 20, borderRadius: 12, boxShadow: '0 2px 10px rgba(0,0,0,0.05)' }}
      >
        <Table
          columns={columns}
          dataSource={recentAppointments}
          rowKey="id"
          pagination={false}
          locale={{ emptyText: 'Chưa có lịch hẹn nào gần đây.' }}
        />
      </Card>
    </div>
  )
}
