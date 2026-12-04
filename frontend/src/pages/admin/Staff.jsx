import { useState, useEffect } from 'react'
import {
  Table, Card, Button, Input, Tag, Space, Modal, Form, Typography,
  Switch, Row, Col, Popconfirm, Avatar, Select, DatePicker
} from 'antd'
import {
  SearchOutlined, EditOutlined, ReloadOutlined, PlusOutlined,
  DeleteOutlined, UserOutlined, UploadOutlined, CameraOutlined,
  LockOutlined
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { getUsers, createUser, updateUser, deleteUser, toggleActive, resetPassword } from '../../api/users'
import { formatDate } from '../../utils/helpers'
import toast from 'react-hot-toast'

const { Title, Text } = Typography
const { Option } = Select

export default function Staff() {
  const [staffList, setStaffList] = useState([])
  const [loading, setLoading] = useState(false)
  const [search, setSearch] = useState('')
  const [createModal, setCreateModal] = useState(false)
  const [editModal, setEditModal] = useState(false)
  const [resetModalOpen, setResetModalOpen] = useState(false)
  const [selectedStaff, setSelectedStaff] = useState(null)

  const [createForm] = Form.useForm()
  const [editForm] = Form.useForm()
  const [resetForm] = Form.useForm()

  const [createAvatarFile, setCreateAvatarFile] = useState(null)
  const [createAvatarPreview, setCreateAvatarPreview] = useState(null)
  const [editAvatarFile, setEditAvatarFile] = useState(null)
  const [editAvatarPreview, setEditAvatarPreview] = useState(null)

  useEffect(() => {
    fetchStaff()
  }, [])

  const fetchStaff = async () => {
    setLoading(true)
    try {
      const res = await getUsers({ role: 'receptionist', search })
      setStaffList(res.data.results || res.data || [])
    } catch {
      toast.error('Không thể tải danh sách nhân viên lễ tân.')
    } finally {
      setLoading(false)
    }
  }

  const handleAvatarFile = (file, setFile, setPreview) => {
    if (!file) return
    if (!file.type.startsWith('image/')) {
      toast.error('Vui lòng chọn tệp hình ảnh (JPG, PNG, WEBP)!')
      return
    }
    setFile(file)
    setPreview(URL.createObjectURL(file))
  }

  const extractErrorMsg = (err, fallback) => {
    const data = err.response?.data
    if (typeof data === 'string') return data
    if (data && typeof data === 'object') {
      const firstVal = Object.values(data)[0]
      return Array.isArray(firstVal) ? firstVal[0] : firstVal
    }
    return fallback
  }

  const handleCreate = async (values) => {
    try {
      const formData = new FormData()
      formData.append('role', 'receptionist')
      Object.keys(values).forEach((key) => {
        const val = values[key]
        if (val !== undefined && val !== null && val !== '') {
          if (key === 'date_of_birth') {
            formData.append(key, dayjs.isDayjs(val) ? val.format('YYYY-MM-DD') : val)
          } else {
            formData.append(key, val)
          }
        }
      })
      if (createAvatarFile) {
        formData.append('avatar', createAvatarFile)
      }

      await createUser(formData)
      toast.success('Tạo tài khoản nhân viên Lễ tân thành công!')
      setCreateModal(false)
      createForm.resetFields()
      setCreateAvatarFile(null)
      setCreateAvatarPreview(null)
      fetchStaff()
    } catch (err) {
      toast.error(extractErrorMsg(err, 'Lỗi khi tạo tài khoản nhân viên lễ tân.'))
    }
  }

  const handleEdit = (record) => {
    setSelectedStaff(record)
    setEditAvatarFile(null)
    setEditAvatarPreview(record.avatar || null)
    editForm.setFieldsValue({
      first_name: record.first_name || '',
      last_name: record.last_name || '',
      phone: record.phone || '',
      email: record.email || '',
      address: record.address || '',
      gender: record.gender || undefined,
      date_of_birth: record.date_of_birth ? dayjs(record.date_of_birth) : null,
    })
    setEditModal(true)
  }

  const handleSaveEdit = async (values) => {
    try {
      const formData = new FormData()
      Object.keys(values).forEach((key) => {
        const val = values[key]
        if (val !== undefined && val !== null) {
          if (key === 'date_of_birth') {
            if (val) formData.append(key, dayjs.isDayjs(val) ? val.format('YYYY-MM-DD') : val)
          } else {
            formData.append(key, val)
          }
        }
      })
      if (editAvatarFile) {
        formData.append('avatar', editAvatarFile)
      }

      await updateUser(selectedStaff.id, formData)
      toast.success('Cập nhật thông tin nhân viên thành công!')
      setEditModal(false)
      setEditAvatarFile(null)
      setEditAvatarPreview(null)
      fetchStaff()
    } catch (err) {
      toast.error(extractErrorMsg(err, 'Lỗi khi cập nhật thông tin nhân viên.'))
    }
  }

  const handleToggleActive = async (id) => {
    try {
      await toggleActive(id)
      toast.success('Đã cập nhật trạng thái làm việc của nhân viên!')
      fetchStaff()
    } catch {
      toast.error('Không thể cập nhật trạng thái.')
    }
  }

  const handleResetPassword = async (values) => {
    try {
      await resetPassword(selectedStaff.id, { new_password: values.new_password })
      toast.success(`Đã đổi mật khẩu cho ${selectedStaff.username}!`)
      setResetModalOpen(false)
      resetForm.resetFields()
    } catch {
      toast.error('Lỗi khi đặt lại mật khẩu.')
    }
  }

  const handleDelete = async (id) => {
    try {
      await deleteUser(id)
      toast.success('Đã xóa tài khoản nhân viên!')
      fetchStaff()
    } catch {
      toast.error('Không thể xóa nhân viên này.')
    }
  }

  const columns = [
    {
      title: 'Nhân viên',
      key: 'name',
      render: (_, r) => (
        <Space align="center" size={14}>
          <Avatar
            size={48}
            src={r.avatar}
            icon={<UserOutlined />}
            style={{
              backgroundColor: r.avatar ? 'transparent' : '#52c41a',
              border: '2px solid #b7eb8f',
              flexShrink: 0,
            }}
          />
          <div>
            <Text strong style={{ color: '#003366', fontSize: 14 }}>
              {`${r.first_name || ''} ${r.last_name || ''}`.trim() || r.username}
            </Text>
            <div style={{ fontSize: 12, color: '#8c8c8c', marginTop: 2 }}>
              Tài khoản: <code>{r.username}</code> | SĐT: {r.phone || 'Chưa có'}
            </div>
            {r.email && <div style={{ fontSize: 12, color: '#64748b' }}>Email: {r.email}</div>}
          </div>
        </Space>
      ),
    },
    {
      title: 'Chức vụ',
      key: 'role',
      render: () => <Tag color="green">Nhân viên Lễ tân</Tag>,
    },
    {
      title: 'Giới tính & Ngày sinh',
      key: 'dob',
      render: (_, r) => (
        <div>
          <div>{r.gender === 'M' ? 'Nam' : r.gender === 'F' ? 'Nữ' : r.gender === 'O' ? 'Khác' : 'Chưa cập nhật'}</div>
          <div style={{ fontSize: 12, color: '#64748b' }}>
            {r.date_of_birth ? `${formatDate(r.date_of_birth)}${r.age ? ` (${r.age} tuổi)` : ''}` : 'Chưa có ngày sinh'}
          </div>
        </div>
      ),
    },
    {
      title: 'Trạng thái',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (active, r) => (
        <Popconfirm
          title={active ? 'Khóa tài khoản nhân viên này?' : 'Kích hoạt lại tài khoản?'}
          onConfirm={() => handleToggleActive(r.id)}
        >
          <Switch checked={active} checkedChildren="Hoạt động" unCheckedChildren="Khóa" />
        </Popconfirm>
      ),
    },
    {
      title: 'Thao tác',
      key: 'action',
      render: (_, r) => (
        <Space wrap>
          <Button size="small" icon={<EditOutlined />} onClick={() => handleEdit(r)}>
            Sửa
          </Button>
          <Button
            size="small"
            icon={<LockOutlined />}
            onClick={() => {
              setSelectedStaff(r)
              resetForm.resetFields()
              setResetModalOpen(true)
            }}
          >
            Đổi MK
          </Button>
          <Popconfirm title="Xác nhận xóa tài khoản nhân viên này?" onConfirm={() => handleDelete(r.id)}>
            <Button size="small" danger icon={<DeleteOutlined />}>
              Xóa
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <div>
          <Title level={3} style={{ margin: 0, color: '#003366' }}>QUẢN LÝ NHÂN VIÊN LỄ TÂN</Title>
          <Text type="secondary">
            Tạo tài khoản và quản lý hồ sơ nhân sự Lễ tân trực quầy tiếp đón, chấm ca & thu ngân viện phí
          </Text>
        </div>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setCreateAvatarFile(null)
            setCreateAvatarPreview(null)
            createForm.resetFields()
            setCreateModal(true)
          }}
        >
          Thêm nhân viên Lễ tân
        </Button>
      </div>

      <Card style={{ marginBottom: 16, borderRadius: 12 }}>
        <Space>
          <Input
            placeholder="Tìm theo tên nhân viên, username, SĐT..."
            prefix={<SearchOutlined />}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onPressEnter={fetchStaff}
            style={{ width: 320 }}
          />
          <Button icon={<SearchOutlined />} onClick={fetchStaff}>Tìm kiếm</Button>
          <Button icon={<ReloadOutlined />} onClick={() => { setSearch(''); fetchStaff() }}>Làm mới</Button>
        </Space>
      </Card>

      <Card style={{ borderRadius: 12 }}>
        <Table
          columns={columns}
          dataSource={staffList}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
          locale={{ emptyText: 'Chưa có nhân viên lễ tân nào.' }}
        />
      </Card>

      {/* Modal thêm nhân viên lễ tân mới */}
      <Modal
        title="Tạo tài khoản Nhân viên Lễ tân mới"
        open={createModal}
        onCancel={() => setCreateModal(false)}
        footer={null}
        width={680}
      >
        <Form form={createForm} layout="vertical" onFinish={handleCreate}>
          <div style={{ background: '#f8fafc', padding: '14px 18px', borderRadius: 10, marginBottom: 18, border: '1px solid #e2e8f0' }}>
            <Text strong style={{ color: '#003366', display: 'block', marginBottom: 10 }}>
              <CameraOutlined style={{ marginRight: 6, color: '#52c41a' }} />
              Ảnh đại diện nhân viên (không bắt buộc):
            </Text>
            <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
              <Avatar
                size={72}
                src={createAvatarPreview}
                icon={<UserOutlined style={{ fontSize: 36 }} />}
                style={{
                  backgroundColor: createAvatarPreview ? 'transparent' : '#f6ffed',
                  color: '#52c41a',
                  border: '2px dashed #b7eb8f',
                  flexShrink: 0,
                }}
              />
              <div>
                <input
                  type="file"
                  id="create-staff-avatar-input"
                  accept="image/png, image/jpeg, image/jpg, image/webp"
                  style={{ display: 'none' }}
                  onChange={(e) => handleAvatarFile(e.target.files?.[0], setCreateAvatarFile, setCreateAvatarPreview)}
                />
                <Space>
                  <Button icon={<UploadOutlined />} onClick={() => document.getElementById('create-staff-avatar-input').click()}>
                    Chọn ảnh từ máy tính
                  </Button>
                  {createAvatarPreview && (
                    <Button danger onClick={() => { setCreateAvatarFile(null); setCreateAvatarPreview(null) }}>
                      Hủy ảnh
                    </Button>
                  )}
                </Space>
              </div>
            </div>
          </div>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item name="first_name" label="Họ và tên đệm" rules={[{ required: true, message: 'Vui lòng nhập họ đệm!' }]}>
                <Input placeholder="Ví dụ: Nguyễn Thị" />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item name="last_name" label="Tên nhân viên" rules={[{ required: true, message: 'Vui lòng nhập tên!' }]}>
                <Input placeholder="Ví dụ: Lan" />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item name="username" label="Tên đăng nhập" rules={[{ required: true, message: 'Vui lòng nhập tên đăng nhập!' }]}>
                <Input placeholder="Ví dụ: letan2" />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item name="password" label="Mật khẩu" rules={[{ required: true, min: 6, message: 'Mật khẩu tối thiểu 6 ký tự!' }]}>
                <Input.Password placeholder="Nhập mật khẩu" />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item name="phone" label="Số điện thoại">
                <Input placeholder="09xxxxxxxx" />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item name="email" label="Email" rules={[{ type: 'email', message: 'Email không hợp lệ!' }]}>
                <Input placeholder="letan@nhakhoadanang.com" />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item name="gender" label="Giới tính" initialValue="F">
                <Select>
                  <Option value="M">Nam</Option>
                  <Option value="F">Nữ</Option>
                  <Option value="O">Khác</Option>
                </Select>
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item name="date_of_birth" label="Ngày sinh">
                <DatePicker format="DD/MM/YYYY" placeholder="Chọn ngày sinh" style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item name="address" label="Địa chỉ">
            <Input placeholder="Nhập địa chỉ cư trú..." />
          </Form.Item>

          <div style={{ textAlign: 'right', marginTop: 16 }}>
            <Button style={{ marginRight: 8 }} onClick={() => setCreateModal(false)}>Hủy</Button>
            <Button type="primary" htmlType="submit">Tạo tài khoản Lễ tân</Button>
          </div>
        </Form>
      </Modal>

      {/* Modal chỉnh sửa nhân viên */}
      <Modal
        title={`Cập nhật hồ sơ Lễ tân: ${selectedStaff?.first_name || ''} ${selectedStaff?.last_name || selectedStaff?.username || ''}`}
        open={editModal}
        onCancel={() => setEditModal(false)}
        footer={null}
        width={680}
      >
        <Form form={editForm} layout="vertical" onFinish={handleSaveEdit}>
          <div style={{ background: '#f8fafc', padding: '14px 18px', borderRadius: 10, marginBottom: 18, border: '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
              <Avatar
                size={72}
                src={editAvatarPreview}
                icon={<UserOutlined style={{ fontSize: 36 }} />}
                style={{ backgroundColor: editAvatarPreview ? 'transparent' : '#f6ffed', color: '#52c41a', border: '2px solid #b7eb8f' }}
              />
              <div>
                <input
                  type="file"
                  id="edit-staff-avatar-input"
                  accept="image/png, image/jpeg, image/jpg, image/webp"
                  style={{ display: 'none' }}
                  onChange={(e) => handleAvatarFile(e.target.files?.[0], setEditAvatarFile, setEditAvatarPreview)}
                />
                <Button icon={<UploadOutlined />} onClick={() => document.getElementById('edit-staff-avatar-input').click()}>
                  Thay đổi ảnh đại diện
                </Button>
              </div>
            </div>
          </div>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item name="first_name" label="Họ và tên đệm">
                <Input />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item name="last_name" label="Tên nhân viên">
                <Input />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item name="phone" label="Số điện thoại">
                <Input />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item name="email" label="Email" rules={[{ type: 'email', message: 'Email không hợp lệ!' }]}>
                <Input />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item name="gender" label="Giới tính">
                <Select allowClear>
                  <Option value="M">Nam</Option>
                  <Option value="F">Nữ</Option>
                  <Option value="O">Khác</Option>
                </Select>
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item name="date_of_birth" label="Ngày sinh">
                <DatePicker format="DD/MM/YYYY" placeholder="Chọn ngày sinh" style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item name="address" label="Địa chỉ">
            <Input />
          </Form.Item>

          <div style={{ textAlign: 'right', marginTop: 16 }}>
            <Button style={{ marginRight: 8 }} onClick={() => setEditModal(false)}>Hủy</Button>
            <Button type="primary" htmlType="submit">Cập nhật</Button>
          </div>
        </Form>
      </Modal>

      {/* Modal đổi mật khẩu */}
      <Modal
        title={`Đổi mật khẩu cho: ${selectedStaff?.username}`}
        open={resetModalOpen}
        onCancel={() => setResetModalOpen(false)}
        footer={null}
      >
        <Form form={resetForm} layout="vertical" onFinish={handleResetPassword}>
          <Form.Item
            name="new_password"
            label="Mật khẩu mới"
            rules={[{ required: true, min: 6, message: 'Mật khẩu mới tối thiểu 6 ký tự!' }]}
          >
            <Input.Password placeholder="Nhập mật khẩu mới" />
          </Form.Item>
          <div style={{ textAlign: 'right', marginTop: 16 }}>
            <Button style={{ marginRight: 8 }} onClick={() => setResetModalOpen(false)}>Hủy</Button>
            <Button type="primary" htmlType="submit">Xác nhận đổi</Button>
          </div>
        </Form>
      </Modal>
    </div>
  )
}
