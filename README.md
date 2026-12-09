# Hệ Thống Quản Lý Và Đặt Lịch Phòng Khám Nha Khoa Trực Tuyến

Đồ án tốt nghiệp Đại học — Khoa Công nghệ Thông tin, Trường Đại học Kiến trúc Đà Nẵng.
- **Sinh viên thực hiện:** Lê Đình Nguyên — MSSV: `2251220246` — Lớp: `22CT5`
- **Giảng viên hướng dẫn:** ThS. Đoàn Duy Bình

---

## 🛠️ Công Nghệ Sử Dụng (Tech Stack)

### Backend
- **Framework:** Python 3.13, Django 4.2, Django REST Framework (DRF)
- **Database:** MySQL 8.0 (`mysqlclient`, `utf8mb4_unicode_ci`)
- **Authentication & RBAC:** JWT (`djangorestframework-simplejwt`), Phân quyền 4 vai trò (`admin`, `doctor`, `receptionist`, `patient`)
- **AI Chatbot:** `google-genai` (Google Gemini) kết hợp bộ tư vấn dữ liệu MySQL trực tiếp
- **Tiện ích:** `django-filter`, `django-cors-headers`, `Pillow`, `python-dotenv`

### Frontend
- **Framework:** React 19, Vite
- **UI Kit:** Ant Design (`antd`), `@ant-design/icons`
- **Routing & HTTP:** React Router, Axios

---

## 🚀 Các Phân Hệ & Chức Năng Chính

1. **Cổng Trang chủ công khai (`/`):**
   - Mô hình **Public-First**: khách truy cập xem ngay dịch vụ, bảng giá niêm yết, đội ngũ bác sĩ trước khi đăng nhập.
   - **Chatbot AI** tư vấn bảng giá, bác sĩ trực hôm nay/ngày mai kèm số khung giờ 30 phút còn trống hoặc đã kín, đồng thời từ chối câu hỏi ngoài quy định/chẩn đoán bệnh.
2. **Phân hệ Bệnh nhân (`/patient/*`):**
   - Tự đăng ký tài khoản (`/register`), xem/cập nhật **Thông tin cá nhân** (`/patient/profile`, tự tính tuổi, ảnh đại diện).
   - Đặt lịch miễn phí theo **16 khung giờ 30 phút** (Ca Sáng `08:00-12:00`, Ca Chiều `13:00-17:00`), **không thu tiền cọc**, khóa ô chống trùng, tự hủy miễn phí trong **30 phút** và xóa mềm lịch sử đã khám.
   - Xem **Sổ bệnh án điện tử** đồng bộ từ bác sĩ và hóa đơn thanh toán.
3. **Phân hệ Bác sĩ (`/doctor/*`):**
   - Chọn ca làm việc theo thời gian thực (`Ca Sáng`, `Ca Chiều`, `Cả Ngày`) và báo nghỉ đột xuất (`report-leave`).
   - Khám lâm sàng, lập bệnh án, kê đơn thuốc và tự động chuyển ca đã khám sang **Lịch sử khám bệnh**.
4. **Phân hệ Lễ tân (`/receptionist/*`):**
   - Quản lý lịch hẹn theo ngày/buổi; điều phối **Đổi Bác sĩ trực cùng ca** khi bác sĩ phụ trách nghỉ đột xuất (đồng bộ khóa ô giờ mới).
   - Tự chấm ca trực hàng ngày (`morning`/`afternoon`/`full`); tiếp nhận tại quầy; lập hóa đơn ràng buộc bệnh án và giải phóng khung giờ 30 phút sau khi thu đủ tiền.
5. **Phân hệ Quản trị viên Admin (`/admin/*`):**
   - **Tổng quan KPI thời gian thực** (`/admin/dashboard`), **Thống kê & Biểu đồ doanh thu** (`/admin/statistics`), **Lịch sử khám bệnh** (`/admin/examination-history`).
   - Tách riêng quản lý **Bác sĩ** (kèm ảnh chân dung), **Nhân viên Lễ tân** (`/admin/staff`), **Tài khoản** (`/admin/accounts`), **Bệnh nhân** (`/admin/patients`) và **Dịch vụ** (`/admin/services`).
   - **Quản lý Ca trực & Bảng tính lương (`/admin/payroll`):** Giám sát ca theo ngày, cấu hình đơn giá lương, tính lương tự động khớp **100% số ca thực tế**, bổ sung **Thưởng thêm & Khấu trừ / Phạt**, xem **Phiếu lương chi tiết** theo ngày làm việc và xác nhận **Chi trả lương**.

---

## 💻 Hướng Dẫn Cài Đặt & Chạy Dự Án (Dành cho Máy Mới)

### Yêu cầu môi trường
- **Python 3.10+** (khuyến nghị Python 3.12 / 3.13)
- **Node.js 18+** (kèm `npm`)
- **MySQL 8.0**

### Bước 1: Tải mã nguồn & Tạo cơ sở dữ liệu MySQL
```bash
git clone https://github.com/DinhNguyen2217/DoAnNhaKhoa.git
cd DoAnNhaKhoa
```
Tạo database rỗng trên MySQL:
```sql
CREATE DATABASE dental_clinic_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### Bước 2: Cấu hình biến môi trường Backend
Sao chép tệp `backend/.env.example` thành `backend/.env` và điền thông tin tài khoản MySQL trên máy của bạn (`DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`):
```bash
cd backend
copy .env.example .env
```
*(Lưu ý: `GEMINI_API_KEY` có thể để trống — Chatbot AI vẫn hoạt động bình thường nhờ bộ tư vấn dữ liệu MySQL cục bộ).*

### Bước 3: Cài đặt thư viện Backend & Nạp dữ liệu
```bash
pip install -r requirements.txt
```
Chọn **1 trong 2 cách** sau để khởi tạo dữ liệu:
- **Cách 1 (Import toàn bộ dữ liệu demo có sẵn):** Import tệp `dental_clinic_db.sql` ở thư mục gốc vào database `dental_clinic_db`, sau đó chạy `python manage.py migrate` để đảm bảo đồng bộ.
- **Cách 2 (Tạo bảng sạch & sinh dữ liệu mẫu chuẩn):**
  ```bash
  python manage.py migrate
  python manage.py seed_data
  ```
Khởi chạy Backend API (`http://localhost:8000`):
```bash
python manage.py runserver 0.0.0.0:8000
```

### Bước 4: Cài đặt & Khởi chạy Frontend
Mở terminal mới tại thư mục `frontend`:
```bash
cd frontend
npm install
npm run dev
```
Truy cập hệ thống tại: **`http://localhost:3000`**

*(Sau khi đã cài xong thư viện và cấu hình `.env`, từ những lần sau có thể bấm đúp `start_project.bat` ở thư mục gốc để bật cả Backend và Frontend).*

---

## 👥 Tài Khoản Mẫu Trải Nghiệm Hệ Thống

| Vai trò | Tên đăng nhập (Username) | Mật khẩu (Password) |
| :--- | :--- | :--- |
| **Quản trị viên (Admin)** | `admin` | `admin123` |
| **Lễ tân (Receptionist)** | `letan1` | `letan123` |
| **Bác sĩ (Doctor)** | `bsminh` | `doctor123` |
| **Bác sĩ 2 (Doctor)** | `bshoa` | `doctor123` |
| **Bệnh nhân (Patient)** | `benhnhan1` | `patient123` |
