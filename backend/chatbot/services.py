"""
Dịch vụ Trợ lý AI tư vấn khách hàng cho Phòng khám Nha khoa Đà Nẵng.
- Chỉ trả lời các câu hỏi trong phạm vi quy định của phòng khám:
  + Bác sĩ đang làm việc hôm nay / ngày mai & tình trạng kín lịch / khung giờ 30p còn trống
  + Bảng giá & danh mục dịch vụ nha khoa từ CSDL
  + Quy trình đặt lịch khung giờ 30 phút, tự hủy trong 30 phút, đổi bác sĩ cùng ca
  + Địa chỉ, giờ mở cửa, thanh toán, tư vấn chăm sóc răng miệng cơ bản (không chẩn đoán/kê đơn)
- Từ chối lịch sự các câu hỏi ngoài phạm vi phòng khám.
"""
import re
import unicodedata
from datetime import date, timedelta

from django.conf import settings
from appointments.serializers import MORNING_SLOTS, AFTERNOON_SLOTS
from appointments.utils import get_active_slot_appointments
from doctors.models import Doctor
from schedules.models import DoctorSchedule
from services.models import Service


def _strip_accents(text: str) -> str:
    text = text.lower().strip()
    text = text.replace('đ', 'd')
    nfkd = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in nfkd if not unicodedata.combining(c))


def _has_phrase(norm_text: str, phrases: list[str]) -> bool:
    for p in phrases:
        if re.search(rf'(?<!\w){re.escape(p)}(?!\w)', norm_text):
            return True
    return False


def _get_doctor_live_schedule_summary(target_date: date) -> list[dict]:
    """Lấy danh sách bác sĩ trực theo ngày và số khung giờ 30 phút đã đặt / còn trống."""
    schedules = list(
        DoctorSchedule.objects.filter(
            date=target_date,
            status__in=['registered', 'approved', 'modified'],
        ).select_related('doctor__user').order_by('doctor__user__first_name')
    )
    active_apps = get_active_slot_appointments().filter(appointment_date=target_date)

    results = []
    for sched in schedules:
        doc = sched.doctor
        if not doc.is_available:
            continue
        doc_name = doc.user.get_full_name() or doc.user.username
        doc_apps = active_apps.filter(doctor=doc)

        morning_booked_slots = list(
            doc_apps.filter(session='morning', time_slot__in=MORNING_SLOTS).values_list('time_slot', flat=True)
        )
        afternoon_booked_slots = list(
            doc_apps.filter(session='afternoon', time_slot__in=AFTERNOON_SLOTS).values_list('time_slot', flat=True)
        )

        morning_free = [s for s in MORNING_SLOTS if s not in morning_booked_slots] if sched.has_morning() else []
        afternoon_free = [s for s in AFTERNOON_SLOTS if s not in afternoon_booked_slots] if sched.has_afternoon() else []

        total_capacity = (len(MORNING_SLOTS) if sched.has_morning() else 0) + (len(AFTERNOON_SLOTS) if sched.has_afternoon() else 0)
        total_free = len(morning_free) + len(afternoon_free)

        results.append({
            'doctor_name': doc_name,
            'specialty': doc.specialty,
            'experience_years': doc.experience_years,
            'consultation_fee': doc.consultation_fee,
            'session': sched.session,
            'session_display': sched.get_session_display(),
            'has_morning': sched.has_morning(),
            'has_afternoon': sched.has_afternoon(),
            'morning_free': morning_free,
            'afternoon_free': afternoon_free,
            'morning_booked_count': len(morning_booked_slots),
            'afternoon_booked_count': len(afternoon_booked_slots),
            'total_free': total_free,
            'total_capacity': total_capacity,
            'is_full': total_free == 0,
        })
    return results


def get_clinic_context() -> str:
    doctors = Doctor.objects.filter(is_available=True).select_related('user')
    doctor_list = "\n".join([
        f"- BS. {d.user.get_full_name() or d.user.username} | Chuyên khoa: {d.specialty} | "
        f"Kinh nghiệm: {d.experience_years} năm | Phí khám: {d.consultation_fee:,.0f}đ"
        for d in doctors
    ])

    services = Service.objects.filter(is_active=True)
    service_list = "\n".join([
        f"- {s.name} | Giá: {s.price:,.0f}đ | Thời gian: {s.duration_minutes} phút"
        + (f" | Nhóm: {s.category}" if s.category else "")
        + (f" | Mô tả: {s.description}" if s.description else "")
        for s in services
    ])

    today = date.today()
    today_summary = _get_doctor_live_schedule_summary(today)
    today_lines = []
    for item in today_summary:
        status_str = "ĐÃ KÍN LỊCH" if item['is_full'] else f"Còn trống {item['total_free']}/{item['total_capacity']} khung giờ 30p"
        detail_parts = []
        if item['has_morning']:
            detail_parts.append(f"Sáng còn {len(item['morning_free'])}/8 ô")
        if item['has_afternoon']:
            detail_parts.append(f"Chiều còn {len(item['afternoon_free'])}/8 ô")
        today_lines.append(
            f"- BS. {item['doctor_name']} ({item['specialty']}): {item['session_display']} — {status_str} ({', '.join(detail_parts)})"
        )
    today_schedule_text = "\n".join(today_lines) or "Hôm nay chưa có bác sĩ đăng ký lịch trực."

    return f"""
THÔNG TIN PHÒNG KHÁM NHA KHOA ĐÀ NẴNG:
- Tên: Phòng khám Nha khoa Đà Nẵng
- Địa chỉ: 54 Nguyễn Lương Bằng, P. Hòa Khánh Bắc, Q. Liên Chiểu, TP. Đà Nẵng
- Hotline / Zalo hỗ trợ: 0901.234.567 | Email: info@nhakhoadanang.com
- Giờ làm việc: Thứ 2 - Thứ 7 (Ca Sáng: 08:00 - 12:00 | Ca Chiều: 13:00 - 17:00). Chủ Nhật nghỉ khám tại quầy, hỗ trợ đặt lịch online 24/7.
- Khung giờ khám 30 phút:
  + Ca Sáng: 8 khung giờ từ 08:00-08:30 đến 11:30-12:00.
  + Ca Chiều: 8 khung giờ từ 13:00-13:30 đến 16:30-17:00.
  + Mỗi khung giờ chỉ nhận 1 bệnh nhân/bác sĩ; khung giờ chỉ mở lại khi bệnh nhân hủy lịch hoặc sau khi khám xong & thanh toán xong.
- Đặt lịch trực tuyến miễn phí, thanh toán tiền mặt hoặc chuyển khoản QR sau khi khám xong.
- Bệnh nhân được tự hủy lịch trong 30 phút kể từ lúc đặt; quá 30 phút liên hệ Lễ tân 0901.234.567.

DANH SÁCH BÁC SĨ:
{doctor_list if doctor_list else "Đang cập nhật danh sách bác sĩ."}

BẢNG GIÁ & DỊCH VỤ NHA KHOA:
{service_list if service_list else "Đang cập nhật bảng giá dịch vụ."}

LỊCH LÀM VIỆC & TÌNH TRẠNG LỊCH HÔM NAY ({today.strftime('%d/%m/%Y')}):
{today_schedule_text}
"""


SYSTEM_PROMPT = """Bạn là Trợ lý AI của Phòng khám Nha khoa Đà Nẵng.
Bạn CHỈ được phép trả lời các câu hỏi thuộc phạm vi quy định của phòng khám:
1. Danh sách bác sĩ, chuyên khoa, lịch làm việc hôm nay/ngày mai và tình trạng lịch (đã kín hay còn trống bao nhiêu khung giờ 30 phút).
2. Bảng giá và thông tin các dịch vụ nha khoa hiện có tại phòng khám.
3. Quy trình đặt lịch khung giờ 30 phút, hủy lịch trong 30 phút, giờ làm việc, địa chỉ, hình thức thanh toán.
4. Hướng dẫn chăm sóc răng miệng cơ bản, KHÔNG chẩn đoán bệnh và KHÔNG kê đơn thuốc.

Nếu người dùng hỏi các chủ đề ngoài phòng khám (thời tiết, tin tức, toán học, lập trình, giải trí...), hãy từ chối lịch sự và nhắc lại các chủ đề phòng khám có thể hỗ trợ.
Trả lời ngắn gọn, rõ ràng bằng tiếng Việt dựa đúng trên dữ liệu được cung cấp.
"""


def _local_dental_consultant(user_message: str) -> str:
    """
    Bộ trả lời tự động dựa trên dữ liệu thực tế trong MySQL của phòng khám.
    Chỉ trả lời các câu hỏi thuộc phạm vi quy định của phòng khám.
    """
    norm = _strip_accents(user_message)
    today = date.today()

    services = list(Service.objects.filter(is_active=True))
    doctors = list(Doctor.objects.filter(is_available=True).select_related('user'))

    # 1. Chào hỏi / Cảm ơn
    if re.fullmatch(r'(xin chao|chao|hi|hello|alo|chao ban|ad|admin|bot|tro ly)[!.?\s]*', norm):
        return (
            "Xin chào bạn! Tôi là Trợ lý AI của **Phòng khám Nha khoa Đà Nẵng**.\n"
            "Tôi chỉ hỗ trợ giải đáp các thông tin theo quy định của phòng khám gồm:\n"
            "• **Bác sĩ trực hôm nay / ngày mai** và tình trạng **đã kín lịch chưa**\n"
            "• **Bảng giá & chi tiết dịch vụ** nha khoa\n"
            "• **Quy trình đặt lịch khung giờ 30 phút** và quy định tự hủy trong 30 phút\n"
            "• **Địa chỉ, giờ mở cửa** và hình thức thanh toán\n\n"
            "Bạn cần kiểm tra thông tin nào ạ?"
        )

    if _has_phrase(norm, ['cam on', 'thank', 'thanks', 'ok ban']):
        return (
            "Rất vui được hỗ trợ bạn! Nếu cần đặt lịch khám theo khung giờ 30 phút, "
            "bạn hãy nhấn **Đăng nhập / Đăng ký ngay** ở góc trên màn hình hoặc gọi **0901.234.567** nhé."
        )

    # 2. Kiểm tra câu hỏi về Lịch trực Bác sĩ hôm nay / ngày mai / đã kín lịch chưa
    asking_schedule_or_doctor = _has_phrase(norm, [
        'bac si', 'bs', 'ai truc', 'ai lam', 'lich truc', 'lich lam',
        'kin lich', 'trong lich', 'con lich', 'con cho', 'con gio',
        'khung gio trong', 'ca sang', 'ca chieu', 'doi ngu'
    ])
    if asking_schedule_or_doctor and not _has_phrase(norm, ['dat lich', 'cach dat', 'huy lich', 'quy trinh', 'bang gia']):
        target_date = today + timedelta(days=1) if _has_phrase(norm, ['ngay mai', 'mai']) else today
        date_label = 'ngày mai' if target_date != today else 'hôm nay'
        summary_list = _get_doctor_live_schedule_summary(target_date)

        parts = [f"**Lịch làm việc & Tình trạng chỗ trống {date_label} ({target_date.strftime('%d/%m/%Y')}):**\n"]
        if summary_list:
            for item in summary_list:
                if item['is_full']:
                    status_badge = "🔴 **ĐÃ KÍN LỊCH**"
                else:
                    status_badge = f"🟢 **Còn trống {item['total_free']}/{item['total_capacity']} khung giờ 30p**"

                parts.append(
                    f"• **BS. {item['doctor_name']}** ({item['specialty']} — {item['experience_years']} năm KN)\n"
                    f"  - Ca đăng ký: **{item['session_display']}** | Tình trạng: {status_badge}"
                )
                if item['has_morning']:
                    m_sample = ", ".join(item['morning_free'][:4]) + ("..." if len(item['morning_free']) > 4 else "")
                    parts.append(
                        f"  - Ca Sáng: còn **{len(item['morning_free'])}/8** ô"
                        + (f" (VD: {m_sample})" if item['morning_free'] else " (Đã kín buổi sáng)")
                    )
                if item['has_afternoon']:
                    a_sample = ", ".join(item['afternoon_free'][:4]) + ("..." if len(item['afternoon_free']) > 4 else "")
                    parts.append(
                        f"  - Ca Chiều: còn **{len(item['afternoon_free'])}/8** ô"
                        + (f" (VD: {a_sample})" if item['afternoon_free'] else " (Đã kín buổi chiều)")
                    )
        else:
            parts.append(f"• {date_label.capitalize()} ({target_date.strftime('%d/%m/%Y')}) hiện chưa có bác sĩ nào đăng ký ca trực cố định trên hệ thống.")
            if doctors:
                parts.append("\n**Đội ngũ bác sĩ hiện có của phòng khám:**")
                for d in doctors:
                    parts.append(f"• **BS. {d.user.get_full_name() or d.user.username}** — {d.specialty} (Phí khám: {d.consultation_fee:,.0f}đ)")

        parts.append("\n💡 *Bạn có thể vào mục **Đặt lịch** để xem trực tiếp từng ô khung giờ 30 phút đang mở hoặc đã khóa.*")
        return "\n".join(parts)

    # 3. Kiểm tra câu hỏi về Quy trình đặt lịch / khung giờ 30p / hủy lịch / đổi bác sĩ
    if _has_phrase(norm, ['dat lich', 'cach dat', 'quy trinh', 'huy lich', 'doi lich', 'chuyen bac si', '30 phut', '30p', 'khung gio']):
        return (
            "**Quy định Đặt lịch & Hủy lịch tại Phòng khám Nha khoa Đà Nẵng:**\n\n"
            "1. **Khung giờ 30 phút chống chờ đợi:**\n"
            "   • Ca Sáng (08:00 - 12:00): 8 ô từ `08:00 - 08:30` đến `11:30 - 12:00`.\n"
            "   • Ca Chiều (13:00 - 17:00): 8 ô từ `13:00 - 13:30` đến `16:30 - 17:00`.\n"
            "   • Mỗi ô chỉ nhận 1 bệnh nhân/bác sĩ. Ô đã đặt hoặc đã chuyển bác sĩ sẽ **bị khóa**, chỉ mở lại khi hủy lịch hoặc khi khám xong & thanh toán xong.\n"
            "2. **Tự hủy lịch trong 30 phút:** Bệnh nhân được tự hủy lịch miễn phí trong vòng **30 phút** kể từ lúc đặt.\n"
            "3. **Đổi giờ / Đổi bác sĩ cùng ca:** Quá 30 phút hoặc khi bác sĩ bận đột xuất, Lễ tân hỗ trợ chuyển sang bác sĩ khác đang trực cùng ca qua Hotline/Zalo **0901.234.567**."
        )

    # 4. Tìm dịch vụ cụ thể hoặc toàn bộ bảng giá dịch vụ
    specific_service_keywords = {
        'cao voi': ['cao voi', 'lay cao', 've sinh rang', 'nha chu'],
        'tay trang': ['tay trang', 'trang rang', 'o vang'],
        'nieng': ['nieng', 'nieng rang', 'chinh nha', 'invisalign', 'mac cai', 'rang ho', 'rang mom', 'khap khenh'],
        'nho rang': ['nho rang', 'rang khon', 'rang 8', 'tieu phau'],
        'tram': ['tram rang', 'han rang', 'sau rang'],
        'tuy': ['chua tuy', 'dieu tri tuy', 'lay tuy'],
        'implant': ['implant', 'trong rang', 'mat rang'],
        'rang su': ['rang su', 'boc su', 'veneer'],
        'tre em': ['tre em', 'nha khoa tre em', 'rang sua'],
        'tong quat': ['kham tong quat', 'kham dinh ky'],
    }

    matched_services = []
    for s in services:
        s_norm = _strip_accents(f"{s.name} {s.category} {s.description}")
        for _, kws in specific_service_keywords.items():
            if _has_phrase(norm, kws) and _has_phrase(s_norm, kws):
                matched_services.append(s)
                break

    asking_pricing_or_services = _has_phrase(norm, ['bang gia', 'gia', 'bao nhieu', 'chi phi', 'dich vu', 'phi kham'])
    if asking_pricing_or_services or matched_services:
        target_list = matched_services if matched_services else services
        if target_list:
            lines = [
                f"• **{s.name}** ({s.category or 'Nha khoa'}): **{s.price:,.0f}đ** (~{s.duration_minutes} phút)"
                + (f"\n  _{s.description}_" if s.description else "")
                for s in target_list
            ]
            header = "**Chi tiết dịch vụ & mức giá bạn đang quan tâm:**" if matched_services else "**Bảng giá & Danh mục Dịch vụ Phòng khám Nha khoa Đà Nẵng:**"
            return (
                f"{header}\n\n" + "\n".join(lines) +
                "\n\n💡 *Thanh toán trực tiếp bằng tiền mặt hoặc chuyển khoản QR tại quầy sau khi khám xong.*"
            )

    # 5. Giờ mở cửa, địa chỉ, liên hệ, thanh toán
    if _has_phrase(norm, ['dia chi', 'o dau', 'gio mo cua', 'lam viec', 'lien he', 'hotline', 'zalo', 'thanh toan', 'chu nhat', 'may gio']):
        return (
            "**Thông tin Phòng khám Nha khoa Đà Nẵng:**\n\n"
            "• 📍 **Địa chỉ:** 54 Nguyễn Lương Bằng, P. Hòa Khánh Bắc, Q. Liên Chiểu, TP. Đà Nẵng\n"
            "• 🕒 **Giờ làm việc:** Thứ 2 – Thứ 7 (**08:00 - 12:00** sáng & **13:00 - 17:00** chiều)\n"
            "• 📅 **Chủ Nhật:** Nghỉ khám tại quầy (Website vẫn nhận đặt lịch online 24/7)\n"
            "• 📞 **Hotline / Zalo:** **0901.234.567** | ✉️ **Email:** info@nhakhoadanang.com\n"
            "• 💳 **Thanh toán:** Tiền mặt hoặc chuyển khoản QR sau khi bác sĩ khám xong."
        )

    # 6. Triệu chứng răng miệng trong phạm vi tư vấn y đức
    if _has_phrase(norm, ['dau rang', 'nhuc rang', 'e buot', 'chay mau nuou', 'sung nuou', 'viem nuou', 'hoi mieng', 'sau rang', 'rang khon']):
        return (
            "**Hướng dẫn chăm sóc cơ bản từ Phòng khám Nha khoa Đà Nẵng:**\n\n"
            "• Bạn nên giữ vệ sinh răng miệng nhẹ nhàng bằng nước muối sinh lý/nước ấm, tránh đồ quá nóng, lạnh hoặc cứng.\n"
            "• **Lưu ý quy định:** Trợ lý AI không chẩn đoán bệnh lý và không kê đơn thuốc. Bạn vui lòng đặt một khung giờ khám 30 phút để bác sĩ chuyên khoa kiểm tra trực tiếp và tư vấn phác đồ phù hợp."
        )

    # 7. Câu hỏi ngoài phạm vi quy định -> Từ chối lịch sự & hướng dẫn chủ đề hợp lệ
    return (
        "Xin lỗi, tôi là Trợ lý AI của **Phòng khám Nha khoa Đà Nẵng** nên chỉ trả lời các câu hỏi nằm trong quy định của phòng khám:\n"
        "• **Bác sĩ làm việc hôm nay / ngày mai** và lịch **đã kín hay còn trống**\n"
        "• **Bảng giá & thông tin các dịch vụ** nha khoa\n"
        "• **Quy trình đặt lịch 30 phút**, tự hủy trong 30 phút, giờ mở cửa & địa chỉ\n\n"
        "Bạn có thể hỏi thử: *\"Hôm nay có bác sĩ nào trực, đã kín lịch chưa?\"* hoặc *\"Bảng giá dịch vụ phòng khám?\"*"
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
        return _local_dental_consultant(user_message)
