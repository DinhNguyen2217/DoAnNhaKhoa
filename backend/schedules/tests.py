from datetime import date
from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from doctors.models import Doctor
from patients.models import Patient
from appointments.models import Appointment
from schedules.models import DoctorSchedule, StaffAttendance, StaffSalaryConfig, PayrollRecord


class PayrollCalculationAndPaymentTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_test', password='pw', role='admin', first_name='Admin'
        )
        self.doctor_user = User.objects.create_user(
            username='doc_test', password='pw', role='doctor', first_name='Bác sĩ', last_name='Minh'
        )
        self.doctor = Doctor.objects.create(user=self.doctor_user, specialty='Tổng quát')

        self.rec_user = User.objects.create_user(
            username='rec_test', password='pw', role='receptionist', first_name='Lễ tân', last_name='Lan'
        )
        self.rec_idle = User.objects.create_user(
            username='rec_idle', password='pw', role='receptionist', first_name='Lễ tân', last_name='Nghỉ'
        )
        self.patient_user = User.objects.create_user(
            username='pat_test', password='pw', role='patient', first_name='Bệnh nhân'
        )
        self.patient = Patient.objects.create(user=self.patient_user)

        StaffSalaryConfig.objects.create(
            user=self.doctor_user, base_salary=0, shift_rate=400000, commission_per_patient=50000, allowance=500000
        )
        StaffSalaryConfig.objects.create(
            user=self.rec_user, base_salary=5000000, shift_rate=200000, commission_per_patient=10000, allowance=500000
        )
        StaffSalaryConfig.objects.create(
            user=self.rec_idle, base_salary=5000000, shift_rate=200000, commission_per_patient=10000, allowance=500000
        )

    def test_exact_shifts_deduction_and_mark_paid(self):
        # Doctor: 1 full (2 ca) + 1 morning (1 ca) + 1 cancelled (excluded) = 3 ca
        DoctorSchedule.objects.create(doctor=self.doctor, date=date(2026, 12, 1), session='full', status='registered')
        DoctorSchedule.objects.create(doctor=self.doctor, date=date(2026, 12, 2), session='morning', status='approved')
        DoctorSchedule.objects.create(doctor=self.doctor, date=date(2026, 12, 3), session='full', status='cancelled')

        # Completed appointments: 12-01 morning (count for both doc & rec_user) and 12-02 afternoon (count for doc, NOT rec_user who only worked 12-01 full)
        Appointment.objects.create(
            patient=self.patient, doctor=self.doctor, appointment_date=date(2026, 12, 1),
            session='morning', time_slot='08:00 - 08:30', status='completed'
        )
        Appointment.objects.create(
            patient=self.patient, doctor=self.doctor, appointment_date=date(2026, 12, 2),
            session='afternoon', time_slot='13:00 - 13:30', status='completed'
        )

        # Receptionist Lan: 1 full on 12-01 = 2 ca; Receptionist Nghỉ: 0 ca
        StaffAttendance.objects.create(user=self.rec_user, date=date(2026, 12, 1), session='full')

        self.client.force_authenticate(user=self.admin)
        res = self.client.post('/api/schedules/payrolls/calculate/', {'month': 12, 'year': 2026}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        payrolls = {p['user']: p for p in res.data['payrolls']}

        # Doctor: 3 ca * 400k + 2 BN * 50k + 500k allowance = 1,800,000
        doc_p = payrolls[self.doctor_user.id]
        self.assertEqual(Decimal(str(doc_p['total_shifts'])), Decimal('3.0'))
        self.assertEqual(doc_p['morning_shifts'], 2)
        self.assertEqual(doc_p['afternoon_shifts'], 1)
        self.assertEqual(doc_p['total_patients_examined'], 2)
        self.assertEqual(Decimal(str(doc_p['net_salary'])), Decimal('1800000.00'))
        self.assertEqual(len(doc_p['shift_details']), 2)

        # Receptionist Lan: 2 ca * 200k + 5,000k base + 1 BN * 10k + 500k allowance = 5,910,000
        rec_p = payrolls[self.rec_user.id]
        self.assertEqual(Decimal(str(rec_p['total_shifts'])), Decimal('2.0'))
        self.assertEqual(rec_p['total_patients_examined'], 1)
        self.assertEqual(Decimal(str(rec_p['net_salary'])), Decimal('5910000.00'))

        # Idle receptionist: 0 ca, 0 BN -> NO fake 44 ca and NO fake base/allowance!
        idle_p = payrolls[self.rec_idle.id]
        self.assertEqual(Decimal(str(idle_p['total_shifts'])), Decimal('0.0'))
        self.assertEqual(idle_p['total_patients_examined'], 0)
        self.assertEqual(Decimal(str(idle_p['net_salary'])), Decimal('0.00'))

        # Adjust bonus + deduction/penalty
        adj_res = self.client.post(
            f"/api/schedules/payrolls/{doc_p['id']}/adjust/",
            {'bonus': 200000, 'deduction': 150000, 'note': 'Thưởng trực tốt, trừ đi trễ 1 buổi'},
            format='json'
        )
        self.assertEqual(adj_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(adj_res.data['net_salary'])), Decimal('1850000.00'))

        # Recalculate preserves bonus/deduction
        res2 = self.client.post('/api/schedules/payrolls/calculate/', {'month': 12, 'year': 2026}, format='json')
        doc_p2 = next(p for p in res2.data['payrolls'] if p['user'] == self.doctor_user.id)
        self.assertEqual(Decimal(str(doc_p2['net_salary'])), Decimal('1850000.00'))

        # Mark paid with long Vietnamese method name (25 chars > old 20-char limit)
        pay_res = self.client.post(
            f"/api/schedules/payrolls/{doc_p['id']}/mark-paid/",
            {'payment_method': 'Chuyển khoản QR ngân hàng', 'note': 'Đã chuyển khoản lương T12'},
            format='json'
        )
        self.assertEqual(pay_res.status_code, status.HTTP_200_OK)
        self.assertEqual(pay_res.data['status'], 'paid')
        self.assertEqual(pay_res.data['payment_method'], 'Chuyển khoản QR ngân hàng')

        # Cannot adjust or re-pay an already paid payroll
        adj_after = self.client.post(
            f"/api/schedules/payrolls/{doc_p['id']}/adjust/",
            {'bonus': 0, 'deduction': 0},
            format='json'
        )
        self.assertEqual(adj_after.status_code, status.HTTP_400_BAD_REQUEST)
        pay_again = self.client.post(
            f"/api/schedules/payrolls/{doc_p['id']}/mark-paid/",
            {'payment_method': 'Tiền mặt tại quầy'},
            format='json'
        )
        self.assertEqual(pay_again.status_code, status.HTTP_400_BAD_REQUEST)
