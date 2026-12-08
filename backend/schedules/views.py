from datetime import date
from decimal import Decimal, InvalidOperation
from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from accounts.models import User
from accounts.permissions import IsAdmin, IsDoctor, IsAdminOrReceptionist
from appointments.models import Appointment
from .models import DoctorSchedule, StaffSalaryConfig, PayrollRecord, StaffAttendance
from .serializers import (
    DoctorScheduleSerializer,
    DoctorScheduleCreateSerializer,
    DoctorScheduleAdminUpdateSerializer,
    StaffSalaryConfigSerializer,
    PayrollRecordSerializer,
    StaffAttendanceSerializer,
)


class DoctorScheduleViewSet(viewsets.ModelViewSet):
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['doctor', 'date', 'session', 'status']
    search_fields = ['doctor__user__first_name', 'doctor__user__last_name']
    ordering_fields = ['date', 'created_at']

    def get_queryset(self):
        user = self.request.user
        # Bác sĩ chỉ xem lịch của mình
        if user.role == 'doctor':
            return DoctorSchedule.objects.filter(
                doctor=user.doctor_profile
            ).select_related('doctor__user').order_by('-date')
        # Admin, lễ tân xem tất cả
        return DoctorSchedule.objects.select_related('doctor__user').all().order_by('-date')

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'by_date', 'daily_overview', 'my_schedules', 'my_schedules_underscore']:
            return [IsAuthenticated()]
        if self.action == 'create':
            return [IsAuthenticated()]
        if self.action in ['update', 'partial_update', 'destroy', 'report_leave']:
            # Bác sĩ sửa/báo nghỉ lịch của mình, Admin sửa tất cả
            return [IsAuthenticated()]
        return [IsAdmin()]

    def get_serializer_class(self):
        if self.action == 'create':
            return DoctorScheduleCreateSerializer
        if self.action in ['update', 'partial_update']:
            user = self.request.user
            if user.role == 'admin':
                return DoctorScheduleAdminUpdateSerializer
            return DoctorScheduleCreateSerializer
        return DoctorScheduleSerializer

    def create(self, request, *args, **kwargs):
        from doctors.models import Doctor
        user = request.user
        if user.role == 'doctor':
            doctor, _ = Doctor.objects.get_or_create(user=user)
        elif user.role == 'admin':
            doctor_id = request.data.get('doctor')
            doctor = Doctor.objects.filter(id=doctor_id).first() if doctor_id else Doctor.objects.first()
        else:
            return Response({'detail': 'Chỉ có bác sĩ hoặc quản trị viên mới được đăng ký lịch.'}, status=status.HTTP_403_FORBIDDEN)

        date_val = request.data.get('date')
        if not date_val:
            return Response({'date': ['Vui lòng chọn ngày làm việc.']}, status=status.HTTP_400_BAD_REQUEST)

        from datetime import date as dt_date
        try:
            parsed_date = dt_date.fromisoformat(str(date_val))
            if parsed_date < dt_date.today():
                return Response({'date': ['Không thể đăng ký lịch cho ngày đã qua.']}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError:
            return Response({'date': ['Định dạng ngày không hợp lệ.']}, status=status.HTTP_400_BAD_REQUEST)

        session_val = request.data.get('session', 'full')
        note_val = request.data.get('note', '')

        schedule, created = DoctorSchedule.objects.update_or_create(
            doctor=doctor,
            date=date_val,
            defaults={
                'session': session_val,
                'note': note_val,
                'status': 'registered' if user.role == 'doctor' else 'approved'
            }
        )
        return Response(
            DoctorScheduleSerializer(schedule).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    def perform_create(self, serializer):
        doctor, _ = Doctor.objects.get_or_create(user=self.request.user)
        serializer.save(doctor=doctor, status='registered')

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        user = request.user
        # Bác sĩ chỉ được sửa lịch của mình
        if user.role == 'doctor' and instance.doctor != user.doctor_profile:
            return Response({'detail': 'Bạn không có quyền sửa lịch này.'}, status=status.HTTP_403_FORBIDDEN)
        # Khi admin sửa, đánh dấu status là modified
        partial = kwargs.pop('partial', False)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        if user.role == 'admin':
            serializer.save(status='modified')
        else:
            serializer.save()
        return Response(DoctorScheduleSerializer(instance).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        user = request.user
        # Bác sĩ chỉ xóa lịch của mình, admin xóa tất cả
        if user.role == 'doctor' and instance.doctor != user.doctor_profile:
            return Response({'detail': 'Bạn không có quyền xóa lịch này.'}, status=status.HTTP_403_FORBIDDEN)
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], url_path='report-leave')
    def report_leave(self, request, pk=None):
        """
        Bác sĩ hoặc Admin báo nghỉ đột xuất cho ca làm việc đã đăng ký.
        Chuyển trạng thái ca trực sang 'cancelled' để Lễ tân nhận cảnh báo và
        điều phối chuyển bệnh nhân sang bác sĩ khác đang trực cùng ca.
        """
        instance = self.get_object()
        user = request.user
        if user.role == 'doctor' and instance.doctor != user.doctor_profile:
            return Response({'detail': 'Bạn không có quyền thao tác trên ca trực này.'}, status=status.HTTP_403_FORBIDDEN)
        if user.role not in ['doctor', 'admin']:
            return Response({'detail': 'Không có quyền thực hiện.'}, status=status.HTTP_403_FORBIDDEN)

        reason = request.data.get('note', '').strip() or 'Bác sĩ báo nghỉ đột xuất'
        instance.status = 'cancelled'
        instance.note = reason
        instance.save()
        return Response(DoctorScheduleSerializer(instance).data)

    @action(detail=False, methods=['get'], url_path='my-schedules')
    def my_schedules(self, request):
        """Bác sĩ xem lịch của mình"""
        if request.user.role != 'doctor':
            return Response({'detail': 'Chỉ dành cho bác sĩ.'}, status=status.HTTP_403_FORBIDDEN)
        schedules = DoctorSchedule.objects.filter(
            doctor=request.user.doctor_profile
        ).order_by('-date')
        serializer = DoctorScheduleSerializer(schedules, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='my_schedules')
    def my_schedules_underscore(self, request):
        return self.my_schedules(request)

    @action(detail=False, methods=['get'], url_path='by-date')
    def by_date(self, request):
        """Lấy lịch làm việc theo ngày - dùng cho trang đặt lịch hẹn"""
        date_param = request.query_params.get('date')
        if not date_param:
            return Response({'detail': 'Vui lòng cung cấp ngày (date).'}, status=status.HTTP_400_BAD_REQUEST)
        schedules = DoctorSchedule.objects.filter(
            date=date_param, status__in=['registered', 'approved', 'modified']
        ).select_related('doctor__user')
        serializer = DoctorScheduleSerializer(schedules, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='daily-overview')
    def daily_overview(self, request):
        """
        Admin xem giám sát ca làm việc theo ngày:
        Biết được ngày hôm đó có ai đi làm và làm gì (danh sách bệnh nhân, công việc phụ trách).
        """
        target_date_str = request.query_params.get('date')
        if target_date_str:
            try:
                target_date = date.fromisoformat(target_date_str)
            except ValueError:
                target_date = date.today()
        else:
            target_date = date.today()

        schedules = DoctorSchedule.objects.filter(
            date=target_date,
            status__in=['registered', 'approved', 'modified']
        ).select_related('doctor__user')

        schedule_data = []
        total_patients_today = 0
        total_completed_today = 0

        for s in schedules:
            doctor = s.doctor
            apps = Appointment.objects.filter(
                doctor=doctor,
                appointment_date=target_date
            ).exclude(status='cancelled').select_related('patient__user', 'service')

            patient_list = []
            for a in apps:
                diag = ''
                if hasattr(a, 'medical_record'):
                    diag = a.medical_record.diagnosis

                inv_status = 'none'
                inv_total = 0
                if hasattr(a, 'invoice'):
                    inv_status = a.invoice.status
                    inv_total = float(a.invoice.total_amount)

                patient_list.append({
                    'id': a.id,
                    'patient_name': a.patient.user.get_full_name() or a.patient.user.username,
                    'phone': getattr(a.patient.user, 'phone', ''),
                    'service_name': a.service.name if a.service else 'Khám nha khoa tổng quát',
                    'session': a.session,
                    'session_display': a.get_session_display(),
                    'status': a.status,
                    'status_display': a.get_status_display(),
                    'reason': a.reason,
                    'has_medical_record': hasattr(a, 'medical_record'),
                    'diagnosis': diag,
                    'invoice_status': inv_status,
                    'invoice_total': inv_total,
                })

            completed_cnt = apps.filter(status='completed').count()
            total_patients_today += apps.count()
            total_completed_today += completed_cnt

            schedule_data.append({
                'schedule_id': s.id,
                'doctor_id': doctor.id,
                'doctor_name': doctor.user.get_full_name() or doctor.user.username,
                'specialty': doctor.specialty,
                'phone': getattr(doctor.user, 'phone', ''),
                'session': s.session,
                'session_display': s.get_session_display(),
                'status': s.status,
                'status_display': s.get_status_display(),
                'note': s.note,
                'total_booked': apps.count(),
                'morning_booked': apps.filter(session='morning').count(),
                'afternoon_booked': apps.filter(session='afternoon').count(),
                'completed_count': completed_cnt,
                'patients': patient_list,
            })

        # Danh sách nhân viên lễ tân đối chiếu theo dữ liệu chấm ca thực tế ngày đó
        receptionists = User.objects.filter(role='receptionist', is_active=True).order_by('first_name', 'id')
        att_map = {
            a.user_id: a
            for a in StaffAttendance.objects.filter(date=target_date, user__in=receptionists)
        }
        receptionist_list = []
        for r in receptionists:
            att = att_map.get(r.id)
            receptionist_list.append({
                'id': r.id,
                'name': r.get_full_name() or r.username,
                'phone': r.phone,
                'role': 'Lễ tân tiếp đón & Thu ngân viện phí',
                'has_checked_in': att is not None,
                'session': att.session if att else None,
                'session_display': att.get_session_display() if att else 'Chưa chấm ca',
                'shifts_count': (2 if att.session == 'full' else 1) if att else 0,
                'notes': att.notes if att else '',
                'task': f'Tiếp nhận bệnh nhân, điều phối lịch khám và thu ngân cho {total_patients_today} lượt khám'
            })

        return Response({
            'date': str(target_date),
            'total_doctors_working': len(schedule_data),
            'total_patients_booked': total_patients_today,
            'total_completed': total_completed_today,
            'doctors_working': schedule_data,
            'receptionists': receptionist_list,
        })


class StaffSalaryConfigViewSet(viewsets.ModelViewSet):
    """
    Admin quản lý và tùy chỉnh mức lương cho Bác sĩ & Nhân viên.
    Admin có thể định giá riêng: Lương ca trực, lương cứng, hoa hồng lượt khám.
    """
    permission_classes = [IsAdmin]
    serializer_class = StaffSalaryConfigSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['user__first_name', 'user__last_name', 'user__username']

    def get_queryset(self):
        # Đảm bảo tất cả bác sĩ và lễ tân đều có bản ghi config
        staff_users = User.objects.filter(role__in=['doctor', 'receptionist'])
        for u in staff_users:
            StaffSalaryConfig.objects.get_or_create(
                user=u,
                defaults={
                    'base_salary': 5000000 if u.role == 'receptionist' else 0,
                    'shift_rate': 400000 if u.role == 'doctor' else 200000,
                    'commission_per_patient': 50000 if u.role == 'doctor' else 10000,
                    'allowance': 500000,
                    'note': 'Chế độ đãi ngộ phòng khám'
                }
            )
        return StaffSalaryConfig.objects.select_related('user').all().order_by('user__role', 'user__first_name')


class PayrollRecordViewSet(viewsets.ModelViewSet):
    """
    Admin xem, tự động tính toán và quản lý bảng lương hàng tháng.
    """
    permission_classes = [IsAdmin]
    serializer_class = PayrollRecordSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['month', 'year', 'status']
    ordering_fields = ['year', 'month', 'net_salary']

    def get_queryset(self):
        return PayrollRecord.objects.select_related('user').all().order_by('-year', '-month', 'user__role')

    @action(detail=False, methods=['post'], url_path='calculate')
    def calculate(self, request):
        """
        Tự động tính toán bảng lương tháng cho tất cả nhân sự:
        Số ca làm việc thực tế * Đơn giá lương ca + Lương cứng + Hoa hồng lượt khám + Phụ cấp.
        """
        today = date.today()
        month = int(request.data.get('month', today.month))
        year = int(request.data.get('year', today.year))

        staff_users = User.objects.filter(role__in=['doctor', 'receptionist'], is_active=True).order_by('role', 'first_name', 'id')
        results = []

        for u in staff_users:
            cfg, _ = StaffSalaryConfig.objects.get_or_create(
                user=u,
                defaults={
                    'base_salary': 5000000 if u.role == 'receptionist' else 0,
                    'shift_rate': 400000 if u.role == 'doctor' else 200000,
                    'commission_per_patient': 50000 if u.role == 'doctor' else 10000,
                    'allowance': 500000,
                    'note': 'Chế độ đãi ngộ phòng khám'
                }
            )

            if u.role == 'doctor':
                schedules = DoctorSchedule.objects.filter(
                    doctor__user=u,
                    date__year=year,
                    date__month=month,
                    status__in=['registered', 'approved', 'modified']
                )
                morning_cnt = schedules.filter(session__in=['morning', 'full']).count()
                afternoon_cnt = schedules.filter(session__in=['afternoon', 'full']).count()
                total_shifts = Decimal(str(morning_cnt + afternoon_cnt))

                total_patients = Appointment.objects.filter(
                    doctor__user=u,
                    appointment_date__year=year,
                    appointment_date__month=month,
                    status='completed'
                ).count()
            else:
                # Lễ tân / Nhân viên: Tính đúng 100% theo dữ liệu chấm ca thực tế đã đăng ký trong tháng
                attendances = StaffAttendance.objects.filter(
                    user=u,
                    date__year=year,
                    date__month=month
                )
                morning_cnt = attendances.filter(session__in=['morning', 'full']).count()
                afternoon_cnt = attendances.filter(session__in=['afternoon', 'full']).count()
                total_shifts = Decimal(str(morning_cnt + afternoon_cnt))

                if total_shifts == Decimal('0'):
                    total_patients = 0
                else:
                    morning_dates = list(attendances.filter(session__in=['morning', 'full']).values_list('date', flat=True))
                    afternoon_dates = list(attendances.filter(session__in=['afternoon', 'full']).values_list('date', flat=True))
                    q_filter = Q()
                    if morning_dates:
                        q_filter |= Q(appointment_date__in=morning_dates, session='morning')
                    if afternoon_dates:
                        q_filter |= Q(appointment_date__in=afternoon_dates, session='afternoon')
                    total_patients = Appointment.objects.filter(
                        q_filter,
                        status='completed'
                    ).count() if q_filter else 0

            has_worked = (total_shifts > Decimal('0')) or (total_patients > 0)
            shift_salary = total_shifts * cfg.shift_rate
            base_sal = cfg.base_salary if has_worked else Decimal('0')
            comm_amt = total_patients * cfg.commission_per_patient
            allowance_amt = cfg.allowance if has_worked else Decimal('0')

            payroll, created = PayrollRecord.objects.get_or_create(
                user=u,
                month=month,
                year=year,
                defaults={
                    'total_shifts': total_shifts,
                    'morning_shifts': morning_cnt,
                    'afternoon_shifts': afternoon_cnt,
                    'total_patients_examined': total_patients,
                    'shift_rate_applied': cfg.shift_rate,
                    'shift_salary': shift_salary,
                    'base_salary': base_sal,
                    'commission_amount': comm_amt,
                    'allowance': allowance_amt,
                    'bonus': Decimal('0'),
                    'deduction': Decimal('0'),
                    'net_salary': shift_salary + base_sal + comm_amt + allowance_amt,
                    'status': 'draft',
                }
            )

            if not created and payroll.status != 'paid':
                # Cập nhật số công và đơn giá mới nhất, giữ nguyên bonus/deduction/note do admin đã chỉnh sửa
                payroll.total_shifts = total_shifts
                payroll.morning_shifts = morning_cnt
                payroll.afternoon_shifts = afternoon_cnt
                payroll.total_patients_examined = total_patients
                payroll.shift_rate_applied = cfg.shift_rate
                payroll.shift_salary = shift_salary
                payroll.base_salary = base_sal
                payroll.commission_amount = comm_amt
                payroll.allowance = allowance_amt
                payroll.net_salary = max(
                    Decimal('0'),
                    shift_salary + base_sal + comm_amt + allowance_amt + payroll.bonus - payroll.deduction
                )
                payroll.save()

            results.append(PayrollRecordSerializer(payroll).data)

        return Response({
            'month': month,
            'year': year,
            'total_staff': len(results),
            'payrolls': results
        })

    @action(detail=True, methods=['post', 'patch'], url_path='adjust')
    def adjust(self, request, pk=None):
        """Admin cập nhật Thưởng thêm và Khấu trừ / Phạt cho bảng lương chưa thanh toán."""
        payroll = self.get_object()
        if payroll.status == 'paid':
            return Response(
                {'detail': 'Bảng lương này đã chi trả, không thể chỉnh sửa thưởng/khấu trừ.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            bonus_val = Decimal(str(request.data.get('bonus', payroll.bonus)))
            deduction_val = Decimal(str(request.data.get('deduction', payroll.deduction)))
        except (InvalidOperation, TypeError, ValueError):
            return Response({'detail': 'Giá trị thưởng hoặc khấu trừ không hợp lệ.'}, status=status.HTTP_400_BAD_REQUEST)

        if bonus_val < Decimal('0') or deduction_val < Decimal('0'):
            return Response({'detail': 'Số tiền thưởng và khấu trừ/phạt không được âm.'}, status=status.HTTP_400_BAD_REQUEST)

        payroll.bonus = bonus_val
        payroll.deduction = deduction_val
        if 'note' in request.data:
            payroll.note = request.data.get('note', '')

        gross = (
            payroll.shift_salary
            + payroll.base_salary
            + payroll.commission_amount
            + payroll.allowance
            + payroll.bonus
        )
        payroll.net_salary = max(Decimal('0'), gross - payroll.deduction)
        payroll.save()
        return Response(PayrollRecordSerializer(payroll).data)

    @action(detail=True, methods=['post'], url_path='mark-paid')
    def mark_paid(self, request, pk=None):
        """Xác nhận đã chi trả lương cho nhân sự"""
        payroll = self.get_object()
        if payroll.status == 'paid':
            return Response(
                {'detail': 'Bảng lương này đã được chi trả trước đó.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment_method = (request.data.get('payment_method') or 'Chuyển khoản QR ngân hàng').strip()[:100]
        note = request.data.get('note', '')

        payroll.status = 'paid'
        payroll.paid_at = timezone.now()
        payroll.payment_method = payment_method
        if note:
            payroll.note = note
        payroll.save()

        return Response(PayrollRecordSerializer(payroll).data)


class StaffAttendanceViewSet(viewsets.ModelViewSet):
    """
    Chấm công ca làm việc của Nhân viên (Lễ tân/Bác sĩ) và chuyển sang Admin tính lương.
    """
    serializer_class = StaffAttendanceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['date', 'session', 'user']
    ordering_fields = ['date', 'created_at']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return StaffAttendance.objects.select_related('user').all()
        return StaffAttendance.objects.filter(user=user).select_related('user')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get', 'post'], url_path='check-in')
    def check_in(self, request):
        """
        Nhân viên chấm ca làm việc theo ngày:
        POST: { date: 'YYYY-MM-DD', session: 'morning' | 'afternoon' | 'full', notes: '' }
        GET: Lấy thông tin chấm ca của ngày được truyền ?date=YYYY-MM-DD
        """
        user = request.user
        if request.method == 'GET':
            target_date = request.query_params.get('date', str(date.today()))
            att = StaffAttendance.objects.filter(user=user, date=target_date).first()
            if att:
                return Response(StaffAttendanceSerializer(att).data)
            return Response({'date': target_date, 'session': None, 'is_checked_in': False})

        target_date_str = request.data.get('date') or str(date.today())
        session_choice = request.data.get('session', 'full')
        notes = request.data.get('notes', '')

        if session_choice not in ['morning', 'afternoon', 'full']:
            return Response({'detail': 'Ca làm việc không hợp lệ (phải là morning, afternoon hoặc full).'}, status=status.HTTP_400_BAD_REQUEST)

        att, created = StaffAttendance.objects.update_or_create(
            user=user,
            date=target_date_str,
            defaults={'session': session_choice, 'notes': notes}
        )
        return Response(StaffAttendanceSerializer(att).data, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)

