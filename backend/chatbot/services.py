"""
Dịch vụ Trợ lý AI tư vấn khách hàng cho Phòng khám Nha khoa Đà Nẵng.
- Kết hợp Google Gemini 2.0 với dữ liệu thời gian thực từ CSDL (dịch vụ, bác sĩ, lịch trực).
- Tích hợp bộ tư vấn thông minh từ CSDL (Smart Local Consultant) làm phương án dự phòng
  khi chưa cấu hình GEMINI_API_KEY hoặc khi kết nối API ngoài bị gián đoạn.
- Tuân thủ đạo đức y khoa: chỉ tư vấn thông tin, hướng dẫn chăm sóc cơ bản & đặt lịch,
  tuyệt đối không chẩn đoán thay bác sĩ hoặc kê đơn thuốc.
"""
import re
import unicodedata
from datetime import date, timedelta

from django.conf import settings
from doctors.models import Doctor
from schedules.models import DoctorSchedule
from services.models import Service


def _strip_accents(text: str) -> str:
    text = text.lower().strip()
    text = text.replace('đ', 'd')
    nfkd = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in nfkd if not unicodedata.combining(c))


def get_clinic_context() -> str:
    doctors = Doctor.objects.filter(is_available=True).select_related('user')
    doctor_lines = []
    for d in doctors:
        name = d.user.get_full_name() or d.user.username
        desc = f" | Mô tả: {d.description}" if getattr(d, 'description', '') else ""
        doctor_lines.append(
            f"- BS. {name} | Chuyên khoa: {d.specialty} | "
            f"Kinh nghiệm: {d.experience_years} năm | Phí khám: {d.consultation_fee:,.0f}đ{desc}"
        )
    doctor_list = "\n".join(doctor_lines)

    services = Service.objects.filter(is_active=True)
    service_lines = []
    for s in services:
        cat = f" | Nhóm: {s.category}" if s.category else ""
        desc = f" | Mô tả: {s.description}" if s.description else ""
        service_lines.append(
            f"- {s.name} | Giá: {s.price:,.0f}đ | Thời gian: {s.duration_minutes} phút{cat}{desc}"
        )
    service_list = "\n".join(service_lines)

    today = date.today()
    upcoming_dates = [today + timedelta(days=i) for i in range(4)]
    schedules = DoctorSchedule.objects.filter(
        date__in=upcoming_dates,
        status__in=['registered', 'approved', 'modified'],
    ).select_related('doctor__user').order_by('date', 'doctor__user__first_name')

    today_lines = []
    upcoming_lines = []
    for s in schedules:
        doc_name = s.doctor.user.get_full_name() or s.doctor.user.username
        line = f"- {s.date.strftime('%d/%m/%Y')}: BS. {doc_name} ({s.doctor.specialty}) — {s.get_session_display()}"
        if s.date == today:
            today_lines.append(line)
        else:
            upcoming_lines.append(line)

    today_schedule_text = "\n".join(today_lines) or "Hôm nay chưa có bác sĩ đăng ký lịch trực cụ thể (hệ thống sẽ hỗ trợ sắp xếp bác sĩ phù hợp khi đặt lịch)."
    upcoming_schedule_text = "\n".join(upcoming_lines) or "Vui lòng chọn ngày trên trang Đặt lịch để xem khung giờ trống."

    return f"""
THÔNG TIN PHÒNG KHÁM NHA KHOA ĐÀ NẴNG:
- Tên: Phòng khám Nha khoa Đà Nẵng
- Địa chỉ: 54 Nguyễn Lương Bằng, P. Hòa Khánh Bắc, Q. Liên Chiểu, TP. Đà Nẵng
- Hotline / Zalo hỗ trợ: 0901.234.567 | Email: info@nhakhoadanang.com
- Giờ làm việc: Thứ 2 - Thứ 7 (Ca Sáng: 08:00 - 12:00 | Ca Chiều: 13:00 - 17:00). Chủ Nhật nghỉ khám tại quầy, hỗ trợ đặt lịch online 24/7.
- Cơ chế khung giờ 30 phút chống chờ đợi:
  + Ca Sáng gồm 8 khung giờ: 08:00-08:30, 08:30-09:00, 09:00-09:30, 09:30-10:00, 10:00-10:30, 10:30-11:00, 11:00-11:30, 11:30-12:00.
  + Ca Chiều gồm 8 khung giờ: 13:00-13:30, 13:30-14:00, 14:00-14:30, 14:30-15:00, 15:00-15:30, 15:30-16:00, 16:00-16:30, 16:30-17:00.
  + Mỗi khung giờ 30 phút chỉ tiếp nhận 1 bệnh nhân cho 1 bác sĩ để không phải chờ đợi.
- Chính sách đặt lịch & hủy/đổi lịch:
  + KHÔNG thu tiền đặt cọc trước — đặt lịch miễn phí 100%, thanh toán tiền mặt hoặc chuyển khoản QR sau khi khám xong.
  + Bệnh nhân được TỰ HỦY lịch trực tuyến trong vòng 30 phút kể từ lúc đặt (khung giờ sẽ mở lại ngay cho người khác).
  + Sau 30 phút hoặc nếu bác sĩ ban đầu bận đột xuất, lễ tân hỗ trợ đổi giờ hoặc chuyển sang bác sĩ khác đang trực cùng ca ngày hôm đó qua Hotline/Zalo 0901.234.567.

DANH SÁCH BÁC SĨ ĐANG CÔNG TÁC:
{doctor_list if doctor_list else "Đang cập nhật danh sách bác sĩ."}

BẢNG GIÁ & DỊCH VỤ NHA KHOA:
{service_list if service_list else "Đang cập nhật bảng giá dịch vụ."}

LỊCH TRỰC HÔM NAY ({today.strftime('%d/%m/%Y')}):
{today_schedule_text}

LỊCH TRỰC CÁC NGÀY SẮP TỚI:
{upcoming_schedule_text}

QUY TRÌNH ĐẶT LỊCH CHO KHÁCH HÀNG:
1. Xem dịch vụ và bảng giá trên Trang chủ phòng khám.
2. Nhấn "Đăng ký ngay" (nếu chưa có tài khoản) hoặc "Đăng nhập".
3. Vào mục "Đặt lịch" -> Chọn dịch vụ -> Chọn bác sĩ (hoặc để hệ thống tự sắp xếp).
4. Chọn ngày khám, buổi Sáng/Chiều và 1 khung giờ 30 phút còn trống -> Bấm "Xác nhận đặt lịch".
"""


SYSTEM_PROMPT = """Bạn là Trợ lý AI tư vấn khách hàng chuyên nghiệp, thân thiện của Phòng khám Nha khoa Đà Nẵng.

NHIỆM VỤ CHÍNH CỦA BẠN:
1. Tư vấn chi tiết về các dịch vụ nha khoa, bảng giá niêm yết, thời gian thực hiện dựa trên DỮ LIỆU THỰC TẾ được cung cấp.
2. Giới thiệu đội ngũ bác sĩ chuyên khoa, kinh nghiệm, phí khám và lịch trực của bác sĩ hôm nay/sắp tới.
3. Hướng dẫn quy trình đăng ký/đăng nhập, đặt lịch theo khung giờ 30 phút chống chờ đợi, chính sách KHÔNG cần đặt cọc, tự hủy trong 30 phút và hỗ trợ chuyển bác sĩ khi cần.
4. Khi khách hỏi về triệu chứng phổ biến (đau răng, ê buốt, chảy máu nướu, sâu răng, răng khôn, niềng răng, tẩy trắng, bọc sứ, implant):
   - Giải thích kiến thức chăm sóc răng miệng an toàn, dễ hiểu.
   - Gợi ý dịch vụ khám/điều trị tương ứng có trong bảng giá của phòng khám và khuyên khách đặt lịch khám trực tiếp để bác sĩ kiểm tra chính xác.

NGUYÊN TẮC BẮT BUỘC (Y ĐỨC & AN TOÀN):
- KHÔNG chẩn đoán xác định bệnh lý thay cho bác sĩ.
- KHÔNG tự ý kê đơn thuốc hoặc chỉ định liều lượng thuốc.
- KHÔNG bịa đặt giá cả, tên bác sĩ hay lịch trực ngoài dữ liệu phòng khám được cung cấp.
- Trả lời bằng tiếng Việt rõ ràng, lịch sự, trình bày gạch đầu dòng dễ đọc, kết thúc bằng lời mời hỗ trợ đặt lịch nếu phù hợp.
"""


def _local_dental_consultant(user_message: str) -> str:
    """
    Bộ tư vấn thông minh dựa trên dữ liệu thực tế trong MySQL.
    Đảm bảo chatbot luôn trả lời chính xác, thân thiện khi chưa có GEMINI_API_KEY
    hoặc khi kết nối Gemini bị gián đoạn.
    """
    norm = _strip_accents(user_message)
    today = date.today()

    services = list(Service.objects.filter(is_active=True))
    doctors = list(Doctor.objects.filter(is_available=True).select_related('user'))
    today_schedules = list(
        DoctorSchedule.objects.filter(
            date=today,
            status__in=['registered', 'approved', 'modified'],
        ).select_related('doctor__user')
    )

    # 1. Chào hỏi / Cảm ơn
    if re.fullmatch(r'(xin chao|chao|hi|hello|alo|chao ban|ad|admin|shop|phong kham)[!.?\s]*', norm):
        return (
            "Xin chào bạn! Tôi là Trợ lý AI của **Phòng khám Nha khoa Đà Nẵng**.\n"
            "Tôi có thể hỗ trợ bạn nhanh chóng các nội dung sau:\n"
            "• Tra cứu **bảng giá & chi tiết dịch vụ** nha khoa\n"
            "• Xem **đội ngũ bác sĩ** và **lịch trực hôm nay**\n"
            "• Hướng dẫn **đặt lịch khung giờ 30 phút** (không cần cọc trước, tự hủy trong 30p)\n"
            "• Tư vấn dịch vụ phù hợp với tình trạng răng miệng của bạn\n\n"
            "Bạn đang quan tâm đến dịch vụ hoặc vấn đề răng miệng nào ạ?"
        )

    if any(k in norm for k in ['cam on', 'thank', 'ok ban', 'tot qua']):
        return (
            "Rất vui được hỗ trợ bạn! Nếu bạn muốn đặt lịch khám theo khung giờ 30 phút, "
            "hãy nhấn **Đăng nhập / Đăng ký ngay** ở góc trên màn hình hoặc gọi Hotline/Zalo **0901.234.567** nhé."
        )

    # 2. Tìm dịch vụ cụ thể khớp với câu hỏi của khách hàng
    matched_services = []
    keywords_map = {
        'cao voi': ['cao voi', 'lay cao', 've sinh rang', 'nha chu'],
        'tay trang': ['tay trang', 'trang rang', 'o vang'],
        'nieng': ['nieng', 'chinh nha', 'invisalign', 'mac cai', 'rang ho', 'rang mom', 'khap khenh'],
        'nho rang': ['nho rang', 'rang khon', 'rang 8', 'tieu phau'],
        'tram': ['tram', 'sau rang', 'lo sau', 'han rang'],
        'tuy': ['tuy', 'dieu tri tuy', 'chua tuy', 'dau nhuc'],
        'implant': ['implant', 'trong rang', 'mat rang'],
        'rang su': ['rang su', 'boc su', 'veneer', 'tham my'],
        'tre em': ['tre em', 'be ', 'nhi', 'rang sua'],
        'kham': ['tong quat', 'kham rang', 'kiem tra'],
    }

    for s in services:
        s_norm = _strip_accents(f"{s.name} {s.category} {s.description}")
        words = [w for w in re.split(r'\W+', norm) if len(w) >= 3]
        if any(w in s_norm for w in words):
            matched_services.append(s)
            continue
        for _, kws in keywords_map.items():
            if any(k in norm for k in kws) and any(k in s_norm for k in kws):
                matched_services.append(s)
                break

    # Loại trùng giữ thứ tự
    seen_s = set()
    unique_matched_services = []
    for s in matched_services:
        if s.id not in seen_s:
            seen_s.add(s.id)
            unique_matched_services.append(s)

    # 3. Hỏi về bác sĩ / lịch trực hôm nay
    if any(k in norm for k in ['bac si', 'bs ', 'ai truc', 'lich truc', 'lam viec hom nay', 'chuyen gia']):
        doc_lines = [
            f"• **BS. {d.user.get_full_name() or d.user.username}** — Chuyên khoa: {d.specialty} ({d.experience_years} năm KN, Phí khám: {d.consultation_fee:,.0f}đ)"
            for d in doctors
        ]
        sched_lines = [
            f"• **BS. {s.doctor.user.get_full_name() or s.doctor.user.username}** ({s.doctor.specialty}): {s.get_session_display()}"
            for s in today_schedules
        ]
        reply = "Dưới đây là thông tin **Đội ngũ Bác sĩ** tại Phòng khám Nha khoa Đà Nẵng:\n\n"
        reply += "\n".join(doc_lines) if doc_lines else "• Hiện phòng khám có đội ngũ bác sĩ chuyên khoa giàu kinh nghiệm."
        reply += f"\n\n**Lịch trực hôm nay ({today.strftime('%d/%m/%Y')}):**\n"
        if sched_lines:
            reply += "\n".join(sched_lines)
        else:
            reply += "• Hôm nay chưa có lịch trực cố định được cập nhật trước; khi đặt lịch bạn có thể chọn chế độ **Phòng khám tự sắp xếp bác sĩ** để được tiếp nhận nhanh nhất."
        reply += "\n\n*Lưu ý: Trường hợp bác sĩ đã đặt có việc đột xuất trong ca, lễ tân sẽ hỗ trợ chuyển bạn sang bác sĩ khác đang trực cùng ca nếu bạn đồng ý.*"
        return reply

    # 4. Hỏi về đặt lịch / khung giờ 30p / hủy lịch / đổi lịch / đặt cọc
    if any(k in norm for k in ['dat lich', 'khung gio', '30 phut', '30p', 'huy lich', 'doi lich', 'dat coc', 'tien coc', 'chuyen bac si']):
        return (
            "**Quy trình đặt lịch & Chính sách Khung giờ 30 phút tại Phòng khám:**\n\n"
            "1. **Không cần đặt cọc trước:** Đặt lịch trực tuyến hoàn toàn miễn phí, thanh toán tiền mặt hoặc chuyển khoản QR sau khi khám xong.\n"
            "2. **Chia khung giờ 30 phút chống chờ đợi:**\n"
            "   • Ca Sáng (08:00 - 12:00): 8 khung giờ từ `08:00 - 08:30` đến `11:30 - 12:00`.\n"
            "   • Ca Chiều (13:00 - 17:00): 8 khung giờ từ `13:00 - 13:30` đến `16:30 - 17:00`.\n"
            "   • Mỗi khung giờ chỉ nhận 1 bệnh nhân/bác sĩ; khi bác sĩ hoàn tất bệnh án & lễ tân thu tiền xong hoặc khi có người hủy, khung giờ sẽ mở lại ngay.\n"
            "3. **Chính sách tự hủy & đổi lịch:**\n"
            "   • Bạn có thể **tự hủy lịch miễn phí trong vòng 30 phút** kể từ lúc đặt tại mục *Lịch của tôi*.\n"
            "   • Sau 30 phút, vui lòng liên hệ **Hotline/Zalo: 0901.234.567** để lễ tân hỗ trợ đổi giờ hoặc điều phối sang bác sĩ khác cùng ca.\n\n"
            "Để bắt đầu, bạn chỉ cần nhấn **Đăng nhập** hoặc **Đăng ký ngay** trên thanh menu rồi vào mục **Đặt lịch** nhé!"
        )

    # 5. Hỏi về bảng giá hoặc danh sách dịch vụ chung
    if any(k in norm for k in ['bang gia', 'gia ', 'bao nhieu', 'chi phi', 'dich vu']):
        target_list = unique_matched_services if unique_matched_services else services
        if target_list:
            lines = [
                f"• **{s.name}** ({s.category or 'Nha khoa'}): **{s.price:,.0f}đ** — Thời gian dự kiến ~{s.duration_minutes} phút"
                + (f"\n  _{s.description}_" if s.description else "")
                for s in target_list
            ]
            header = "Các dịch vụ phù hợp với yêu cầu của bạn:" if unique_matched_services else "**Bảng giá Dịch vụ niêm yết tại Phòng khám Nha khoa Đà Nẵng:**"
            return (
                f"{header}\n\n" + "\n".join(lines) +
                "\n\n💡 *Giá dịch vụ được niêm yết minh bạch, không cần đặt cọc khi hẹn lịch. Bạn muốn đặt khung giờ 30 phút cho dịch vụ nào ạ?*"
            )

    # 6. Hỏi về triệu chứng răng miệng (tư vấn an toàn, không chẩn đoán/kê đơn)
    symptom_advice = []
    if any(k in norm for k in ['dau rang', 'nhuc rang', 'e buot', 'sau rang']):
        symptom_advice.append(
            "• Với tình trạng **đau nhức / ê buốt / nghi ngờ sâu răng**, bạn nên giữ vệ sinh nhẹ nhàng bằng nước ấm, tránh nhai đồ quá cứng/nóng/lạnh vào bên răng đau và hạn chế tự ý dùng thuốc giảm đau kéo dài."
        )
    if any(k in norm for k in ['chay mau', 'sung nuou', 'viem nuou', 'hoi mieng', 'cao voi']):
        symptom_advice.append(
            "• Với tình trạng **chảy máu chân răng / vôi răng / viêm nướu**, việc cạo vôi đánh bóng định kỳ 6 tháng/lần kết hợp dùng chỉ nha khoa sẽ giúp làm sạch mảng bám và cải thiện nướu rõ rệt."
        )
    if any(k in norm for k in ['rang khon', 'rang 8', 'moc lech']):
        symptom_advice.append(
            "• Với **răng khôn mọc lệch / đau góc hàm**, bác sĩ cần chụp phim kiểm tra hướng mọc và chân răng trước khi tư vấn có cần nhổ tiểu phẫu hay không."
        )
    if any(k in norm for k in ['nieng', 'ho', 'mom', 'le', 'tham my', 'tay trang', 'rang su', 'mat rang', 'implant']):
        symptom_advice.append(
            "• Với nhu cầu **chỉnh nha / thẩm mỹ răng / phục hình**, bạn nên đặt một buổi thăm khám tổng quát 30 phút để bác sĩ scan/kiểm tra khớp cắn và tư vấn phác đồ phù hợp nhất."
        )

    if symptom_advice or unique_matched_services:
        parts = ["**Tư vấn hỗ trợ từ Phòng khám Nha khoa Đà Nẵng:**\n"]
        if symptom_advice:
            parts.extend(symptom_advice)
        if unique_matched_services:
            parts.append("\n**Dịch vụ liên quan bạn có thể tham khảo:**")
            for s in unique_matched_services[:5]:
                parts.append(f"• **{s.name}**: **{s.price:,.0f}đ** (~{s.duration_minutes} phút)")
        parts.append(
            "\n⚠️ *Lưu ý y khoa: Thông tin trên chỉ mang tính chất tham khảo, không thay thế chẩn đoán trực tiếp của bác sĩ. "
            "Bạn hãy nhấn **Đăng nhập / Đăng ký ngay** để đặt khung giờ 30 phút tới phòng khám kiểm tra chính xác nhé!*"
        )
        return "\n".join(parts)

    # 7. Hỏi về giờ mở cửa, địa chỉ, liên hệ, thanh toán
    if any(k in norm for k in ['dia chi', 'o dau', 'gio mo cua', 'lam viec', 'lien he', 'hotline', 'zalo', 'thanh toan', 'chu nhat']):
        return (
            "**Thông tin liên hệ & Giờ làm việc — Phòng khám Nha khoa Đà Nẵng:**\n\n"
            "• 📍 **Địa chỉ:** 54 Nguyễn Lương Bằng, P. Hòa Khánh Bắc, Q. Liên Chiểu, TP. Đà Nẵng\n"
            "• 🕒 **Giờ mở cửa:** Thứ 2 – Thứ 7 (**08:00 - 12:00** sáng & **13:00 - 17:00** chiều)\n"
            "• 📅 **Chủ Nhật:** Nghỉ khám tại quầy (Website vẫn nhận đặt lịch online 24/7)\n"
            "• 📞 **Hotline / Zalo:** **0901.234.567** | ✉️ **Email:** info@nhakhoadanang.com\n"
            "• 💳 **Thanh toán:** Tiền mặt tại quầy hoặc chuyển khoản / quét mã QR sau khi khám xong."
        )

    # 8. Mặc định hướng dẫn chủ đề hỗ trợ
    return (
        "Cảm ơn bạn đã nhắn tin cho **Phòng khám Nha khoa Đà Nẵng**!\n"
        "Tôi có thể giải đáp chi tiết nếu bạn hỏi cụ thể hơn về:\n"
        "• **Bảng giá dịch vụ** (VD: *\"Giá cạo vôi răng\"*, *\"Bảng giá niềng răng / tẩy trắng\"*)\n"
        "• **Bác sĩ & lịch trực** (VD: *\"Hôm nay có bác sĩ nào trực?\"*)\n"
        "• **Cách đặt lịch 30 phút & hủy lịch** (VD: *\"Quy định đặt lịch 30 phút\"*)\n"
        "• **Địa chỉ & giờ mở cửa** (54 Nguyễn Lương Bằng, Đà Nẵng — Hotline **0901.234.567**)"
    )


def chat_with_gemini(user_message: str, history: list = None) -> str:
    api_key = settings.GEMINI_API_KEY
    if not api_key or api_key == 'YOUR_GEMINI_API_KEY_HERE':
        return _local_dental_consultant(user_message)

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        clinic_context = get_clinic_context()
        full_message = f"{clinic_context}\n\nCâu hỏi của người dùng: {user_message}"

        contents = []
        if history:
            for msg in history:
                contents.append({"role": msg["role"], "parts": [{"text": msg["parts"][0]}]})
        contents.append({"role": "user", "parts": [{"text": full_message}]})

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=contents,
            config={"system_instruction": SYSTEM_PROMPT},
        )
        return response.text or _local_dental_consultant(user_message)

    except Exception:
        # Dự phòng thông minh bằng dữ liệu phòng khám nếu API Gemini quá tải/lỗi mạng
        return _local_dental_consultant(user_message)
