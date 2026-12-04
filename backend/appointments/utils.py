from .models import Appointment


def get_active_slot_appointments():
    """
    Trả về QuerySet các lịch hẹn đang thực sự chiếm giữ khung giờ 30 phút.
    Khung giờ được giải phóng về trạng thái bình thường để người khác đặt khi:
    - Lịch hẹn đã bị hủy ('cancelled') hoặc vắng mặt ('no_show'), HOẶC
    - Bác sĩ đã cập nhật hồ sơ bệnh án VÀ Lễ tân đã xác nhận thanh toán hóa đơn ('paid').
    """
    completed_and_paid_ids = Appointment.objects.filter(
        medical_record__isnull=False,
        invoice__status='paid',
    ).values('id')

    return Appointment.objects.exclude(
        status__in=['cancelled', 'no_show']
    ).exclude(
        id__in=completed_and_paid_ids
    )
