import { useState, useEffect } from 'react'
import {
  Card, Row, Col, Avatar, Typography, Form, Input, Select, DatePicker,
  Button, Tag, Space, Divider, Spin
} from 'antd'
import {
  UserOutlined, CameraOutlined, UploadOutlined, SaveOutlined,
  LockOutlined, IdcardOutlined, PhoneOutlined, MailOutlined,
  MedicineBoxOutlined
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { getProfile, updateProfile, changePassword } from '../../api/auth'
import { useAuth } from '../../context/AuthContext'
import { formatMoney } from '../../utils/helpers'
import toast from 'react-hot-toast'

const { Title, Text } = Typography
const { Option } = Select

const ROLE_BADGE_MAP = {
  patient: { label: 'Bệnh nhân', color: 'blue' },
  receptionist: { label: 'Nhân viên Lễ tân', color: 'green' },
  doctor: { label: 'Bác sĩ chuyên khoa', color: 'geekblue' },
  admin: { label: 'Quản trị viên (Admin)', color: 'red' },
}

const calcAge = (dobValue) => {
  if (!dobValue) return null
  const d = dayjs.isDayjs(dobValue) ? dobValue : dayjs(dobValue)
  if (!d.isValid()) return null
  const today = dayjs()
  let age = today.year() - d.year()
  if (today.month() < d.month() || (today.month() === d.month() && today.date() < d.date())) {
    age -= 1
  }
  return age >= 0 ? age : null
}

export default function Profile() {
  const { user, updateUser } = useAuth()
  const [profile, setProfile] = useState(user || null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [changingPass, setChangingPass] = useState(false)
  const [avatarFile, setAvatarFile] = useState(null)
  const [avatarPreview, setAvatarPreview] = useState(user?.avatar || null)
  const [liveAge, setLiveAge] = useState(user?.age ?? null)

  const [form] = Form.useForm()
  const [passForm] = Form.useForm()

  useEffect(() => {
    fetchProfile()
  }, [])

  const syncFormValues = (data) => {
    setProfile(data)
    setAvatarPreview(data?.avatar || null)
    const dob = data?.date_of_birth ? dayjs(data.date_of_birth) : null
    setLiveAge(data?.age ?? calcAge(dob))
    form.setFieldsValue({
      first_name: data?.first_name || '',
      last_name: data?.last_name || '',
      phone: data?.phone || '',
      email: data?.email || '',
      address: data?.address || '',
      gender: data?.gender || undefined,
      date_of_birth: dob,
      allergies: data?.patient_info?.allergies || '',
      medical_history: data?.patient_info?.medical_history || '',
    })
  }

  const fetchProfile = async () => {
    setLoading(true)
    try {
      const res = await getProfile()
      syncFormValues(res.data)
      updateUser(res.data)
    } catch {
      if (user) syncFormValues(user)
      else toast.error('Không thể tải thông tin cá nhân.')
    } finally {
      setLoading(false)
    }
  }

  const handleAvatarChange = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith('image/')) {
      toast.error('Vui lòng chọn tệp hình ảnh (JPG, PNG, WEBP)!')
      return
    }
    setAvatarFile(file)
    setAvatarPreview(URL.createObjectURL(file))
  }

  const handleSaveProfile = async (values) => {
    setSaving(true)
    try {
      const formData = new FormData()
      formData.append('first_name', values.first_name || '')
      formData.append('last_name', values.last_name || '')
      formData.append('phone', values.phone || '')
      formData.append('email', values.email || '')
      formData.append('address', values.address || '')
      formData.append('gender', values.gender || '')
      if (values.date_of_birth) {
        formData.append('date_of_birth', dayjs(values.date_of_birth).format('YYYY-MM-DD'))
      }
      if (profile?.role === 'patient') {
        formData.append('allergies', values.allergies || '')
        formData.append('medical_history', values.medical_history || '')
      }
      if (avatarFile) {
        formData.append('avatar', avatarFile)
      }

      const res = await updateProfile(formData)
      setAvatarFile(null)
      syncFormValues(res.data)
      updateUser(res.data)
      toast.success('Đã cập nhật thông tin cá nhân & ảnh đại diện thành công!')
    } catch (err) {
      const data = err.response?.data
      const firstErr = typeof data === 'object' ? Object.values(data)[0] : 'Lỗi khi cập nhật thông tin cá nhân.'
      toast.error(Array.isArray(firstErr) ? firstErr[0] : firstErr)
    } finally {
      setSaving(false)
    }
  }

  const handleChangePassword = async (values) => {
    setChangingPass(true)
    try {
      await changePassword(values)
      toast.success('Đổi mật khẩu thành công!')
      passForm.resetFields()
    } catch (err) {
      const data = err.response?.data
      const msg = data?.old_password || data?.confirm_password?.[0] || data?.new_password?.[0] || 'Không thể đổi mật khẩu.'
      toast.error(Array.isArray(msg) ? msg[0] : msg)
    } finally {
      setChangingPass(false)
    }
  }

  if (loading && !profile) {
    return (
      <div style={{ textAlign: 'center', padding: 60 }}>
        <Spin size="large" tip="Đang tải thông tin cá nhân..." />
      </div>
    )
  }

  const roleInfo = ROLE_BADGE_MAP[profile?.role] || { label: profile?.role_display || 'Người dùng', color: 'default' }
  const fullName = `${profile?.first_name || ''} ${profile?.last_name || ''}`.trim() || profile?.username

  return (
    <div style={{ maxWidth: 1020, margin: '24px auto', padding: '0 16px 40px' }}>
      <div style={{ marginBottom: 20 }}>
        <Title level={3} style={{ margin: 0, color: '#003366' }}>
          <IdcardOutlined style={{ marginRight: 8 }} />
          THÔNG TIN CÁ NHÂN
        </Title>
        <Text type="secondary">
          Xem, cập nhật hồ sơ định danh và thay đổi ảnh đại diện tài khoản của bạn
        </Text>
      </div>

      <Row gutter={[20, 20]}>
        {/* Cột trái: Ảnh đại diện & Tóm tắt chức vụ */}
        <Col xs={24} md={8}>
          <Card style={{ borderRadius: 14, textAlign: 'center', boxShadow: '0 2px 10px rgba(0,0,0,0.05)' }}>
            <div style={{ position: 'relative', display: 'inline-block', marginBottom: 14 }}>
              <Avatar
                size={112}
                src={avatarPreview}
                icon={<UserOutlined style={{ fontSize: 52 }} />}
                style={{
                  backgroundColor: avatarPreview ? 'transparent' : '#1890ff',
                  border: '3px solid #91d5ff',
                  boxShadow: '0 4px 14px rgba(24,144,255,0.2)',
                }}
              />
            </div>

            <div>
              <input
                type="file"
                id="profile-avatar-upload-input"
                accept="image/png, image/jpeg, image/jpg, image/webp"
                style={{ display: 'none' }}
                onChange={handleAvatarChange}
              />
              <Button
                icon={<CameraOutlined />}
                onClick={() => document.getElementById('profile-avatar-upload-input').click()}
                style={{ borderRadius: 8, marginBottom: 8 }}
              >
                {avatarPreview ? 'Thay đổi ảnh đại diện' : 'Thêm ảnh đại diện'}
              </Button>
              {avatarFile && (
                <div style={{ fontSize: 12, color: '#16a34a', marginBottom: 8 }}>
                  Đã chọn ảnh mới — Bấm <strong>"Lưu thông tin"</strong> bên phải để áp dụng.
                </div>
              )}
            </div>

            <Title level={4} style={{ margin: '8px 0 4px', color: '#003366' }}>
              {profile?.role === 'doctor' ? `BS. ${fullName}` : fullName}
            </Title>
            <div style={{ marginBottom: 12 }}>
              <Tag color={roleInfo.color} style={{ fontSize: 13, padding: '3px 12px', fontWeight: 600 }}>
                Chức vụ: {roleInfo.label}
              </Tag>
            </div>

            <Divider style={{ margin: '12px 0' }} />

            <div style={{ textAlign: 'left', fontSize: 13, lineHeight: 1.9, color: '#475569' }}>
              <div>
                <strong>Tên đăng nhập:</strong> <code>{profile?.username}</code>
              </div>
              <div>
                <strong>Tuổi:</strong>{' '}
                {liveAge !== null ? <Tag color="cyan">{liveAge} tuổi</Tag> : <Text type="secondary">Chưa cập nhật ngày sinh</Text>}
              </div>
              <div>
                <strong>Giới tính:</strong> {profile?.gender_display || 'Chưa cập nhật'}
              </div>
              <div>
                <PhoneOutlined style={{ marginRight: 6, color: '#1890ff' }} />
                {profile?.phone || 'Chưa cập nhật SĐT'}
              </div>
              <div>
                <MailOutlined style={{ marginRight: 6, color: '#52c41a' }} />
                {profile?.email || 'Chưa cập nhật Email'}
              </div>
            </div>

            {profile?.role === 'doctor' && profile?.doctor_info && (
              <>
                <Divider style={{ margin: '14px 0' }} />
                <div style={{ textAlign: 'left', background: '#f0f5ff', padding: 12, borderRadius: 10, fontSize: 13 }}>
                  <div style={{ fontWeight: 700, color: '#003a8c', marginBottom: 6 }}>
                    <MedicineBoxOutlined style={{ marginRight: 6 }} />
                    Thông tin chuyên môn Bác sĩ
                  </div>
                  <div>Chuyên khoa: <strong>{profile.doctor_info.specialty}</strong></div>
                  <div>Kinh nghiệm: <strong>{profile.doctor_info.experience_years} năm</strong></div>
                  <div>Phí khám: <strong style={{ color: '#eb2f96' }}>{formatMoney(profile.doctor_info.consultation_fee)}</strong></div>
                </div>
              </>
            )}
          </Card>

          {/* Đổi mật khẩu nhanh */}
          <Card
            title={<Space><LockOutlined style={{ color: '#003366' }} /><span>Đổi mật khẩu tài khoản</span></Space>}
            style={{ borderRadius: 14, marginTop: 20, boxShadow: '0 2px 10px rgba(0,0,0,0.05)' }}
          >
            <Form form={passForm} layout="vertical" onFinish={handleChangePassword} size="middle">
              <Form.Item name="old_password" label="Mật khẩu hiện tại" rules={[{ required: true, message: 'Nhập mật khẩu hiện tại!' }]}>
                <Input.Password placeholder="Nhập mật khẩu cũ" />
              </Form.Item>
              <Form.Item name="new_password" label="Mật khẩu mới" rules={[{ required: true, min: 6, message: 'Tối thiểu 6 ký tự!' }]}>
                <Input.Password placeholder="Nhập mật khẩu mới" />
              </Form.Item>
              <Form.Item
                name="confirm_password"
                label="Xác nhận mật khẩu mới"
                dependencies={['new_password']}
                rules={[
                  { required: true, message: 'Xác nhận mật khẩu mới!' },
                  ({ getFieldValue }) => ({
                    validator(_, value) {
                      if (!value || getFieldValue('new_password') === value) return Promise.resolve()
                      return Promise.reject(new Error('Mật khẩu xác nhận không khớp!'))
                    },
                  }),
                ]}
              >
                <Input.Password placeholder="Nhập lại mật khẩu mới" />
              </Form.Item>
              <Button type="primary" htmlType="submit" block loading={changingPass}>
                Cập nhật mật khẩu
              </Button>
            </Form>
          </Card>
        </Col>

        {/* Cột phải: Biểu mẫu chỉnh sửa thông tin cá nhân */}
        <Col xs={24} md={16}>
          <Card
            title={
              <Space>
                <UploadOutlined style={{ color: '#0050b3' }} />
                <span style={{ color: '#003366', fontWeight: 700 }}>Hồ sơ Thông tin Cá nhân chi tiết</span>
              </Space>
            }
            style={{ borderRadius: 14, boxShadow: '0 2px 10px rgba(0,0,0,0.05)' }}
          >
            <Form form={form} layout="vertical" onFinish={handleSaveProfile} size="large">
              <Row gutter={16}>
                <Col xs={24} sm={12}>
                  <Form.Item name="first_name" label="Họ và tên đệm" rules={[{ required: true, message: 'Vui lòng nhập họ đệm!' }]}>
                    <Input placeholder="Ví dụ: Nguyễn Thị" />
                  </Form.Item>
                </Col>
                <Col xs={24} sm={12}>
                  <Form.Item name="last_name" label="Tên" rules={[{ required: true, message: 'Vui lòng nhập tên!' }]}>
                    <Input placeholder="Ví dụ: Lan" />
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col xs={24} sm={8}>
                  <Form.Item name="date_of_birth" label="Ngày tháng năm sinh">
                    <DatePicker
                      format="DD/MM/YYYY"
                      placeholder="Chọn ngày sinh"
                      style={{ width: '100%' }}
                      onChange={(d) => setLiveAge(calcAge(d))}
                    />
                  </Form.Item>
                </Col>
                <Col xs={24} sm={8}>
                  <Form.Item label="Tuổi (Tự động tính)">
                    <Input
                      value={liveAge !== null ? `${liveAge} tuổi` : 'Chưa có ngày sinh'}
                      disabled
                      style={{ color: '#003366', fontWeight: 600 }}
                    />
                  </Form.Item>
                </Col>
                <Col xs={24} sm={8}>
                  <Form.Item name="gender" label="Giới tính">
                    <Select placeholder="Chọn giới tính" allowClear>
                      <Option value="M">Nam</Option>
                      <Option value="F">Nữ</Option>
                      <Option value="O">Khác</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col xs={24} sm={12}>
                  <Form.Item name="phone" label="Số điện thoại">
                    <Input prefix={<PhoneOutlined style={{ color: '#bfbfbf' }} />} placeholder="09xxxxxxxx" />
                  </Form.Item>
                </Col>
                <Col xs={24} sm={12}>
                  <Form.Item name="email" label="Email" rules={[{ type: 'email', message: 'Email không đúng định dạng!' }]}>
                    <Input prefix={<MailOutlined style={{ color: '#bfbfbf' }} />} placeholder="email@example.com" />
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col xs={24} sm={12}>
                  <Form.Item label="Chức vụ / Vai trò">
                    <Input value={roleInfo.label} disabled style={{ color: '#0050b3', fontWeight: 700 }} />
                  </Form.Item>
                </Col>
                <Col xs={24} sm={12}>
                  <Form.Item name="address" label="Địa chỉ liên hệ">
                    <Input placeholder="Nhập địa chỉ hiện tại..." />
                  </Form.Item>
                </Col>
              </Row>

              {profile?.role === 'patient' && (
                <>
                  <Divider orientation="left" style={{ fontSize: 14, color: '#003366' }}>
                    Thông tin sức khỏe & tiền sử y tế
                  </Divider>
                  <Form.Item name="allergies" label="Tiền sử dị ứng thuốc (nếu có)">
                    <Input placeholder="Ví dụ: Dị ứng Penicillin, Lidocaine..." />
                  </Form.Item>
                  <Form.Item name="medical_history" label="Tiền sử bệnh lý (nếu có)">
                    <Input.TextArea rows={2} placeholder="Ví dụ: Cao huyết áp, tiểu đường, đang mang thai..." />
                  </Form.Item>
                </>
              )}

              <div style={{ textAlign: 'right', marginTop: 16 }}>
                <Button
                  type="primary"
                  htmlType="submit"
                  size="large"
                  icon={<SaveOutlined />}
                  loading={saving}
                  style={{ height: 46, padding: '0 28px', borderRadius: 8, fontWeight: 700, background: '#0050b3' }}
                >
                  Lưu thông tin cá nhân
                </Button>
              </div>
            </Form>
          </Card>
        </Col>
      </Row>
    </div>
  )
}
