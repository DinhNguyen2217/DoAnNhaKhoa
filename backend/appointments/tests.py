from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import User
from doctors.models import Doctor
from patients.models import Patient
from services.models import Service
from schedules.models import DoctorSchedule
from medical.models import MedicalRecord
from invoices.models import Invoice


class TimeSlotAvailabilityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.target_date = (date.today() + timedelta(days=1)).isoformat()
        self.today_str = date.today().isoformat()
        self.slot = '09:00 - 09:30'

        # Create users & profiles
        self.admin_user = User.objects.create_user(
            username='admin_test', password='Password123!', role='admin',
            first_name='Quan', last_name='Tri'
        )
        self.doctor_user = User.objects.create_user(
            username='doc_test', password='Password123!', role='doctor',
            first_name='Minh', last_name='Nguyen'
        )
        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialty='Chinh nha',
            experience_years=5,
            consultation_fee=Decimal('100000'),
            is_available=True,
        )
        self.doctor2_user = User.objects.create_user(
            username='doc2_test', password='Password123!', role='doctor',
            first_name='Lan', last_name='Tran'
        )
        self.doctor2 = Doctor.objects.create(
            user=self.doctor2_user,
            specialty='Nha khoa tong quat',
            experience_years=7,
            consultation_fee=Decimal('100000'),
            is_available=True,
        )

        self.patient1_user = User.objects.create_user(
            username='pat1_test', password='Password123!', role='patient',
            first_name='An', last_name='Le'
        )
        self.patient1 = Patient.objects.create(user=self.patient1_user)

        self.patient2_user = User.objects.create_user(
            username='pat2_test', password='Password123!', role='patient',
            first_name='Binh', last_name='Tran'
        )
        self.patient2 = Patient.objects.create(user=self.patient2_user)

        self.recep_user = User.objects.create_user(
            username='recep_test', password='Password123!', role='receptionist',
            first_name='Hoa', last_name='Pham'
        )

        self.service = Service.objects.create(
            name='Kham tong quat & Cao voi rang',
            price=Decimal('200000'),
            duration_minutes=30,
            category='Tong quat',
            is_active=True,
        )

    def test_public_endpoints_accessible_without_login(self):
        res_services = self.client.get('/api/services/')
        res_doctors = self.client.get('/api/doctors/')
        self.assertEqual(res_services.status_code, status.HTTP_200_OK)
        self.assertEqual(res_doctors.status_code, status.HTTP_200_OK)

    def test_slot_released_when_patient_cancels(self):
        self.client.force_authenticate(user=self.patient1_user)
        res = self.client.post('/api/appointments/', {
            'doctor': self.doctor.id,
            'service': self.service.id,
            'appointment_date': self.target_date,
            'session': 'morning',
            'time_slot': self.slot,
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        app_id = res.data['id']

        # Slot must be locked for named doctor
        booked_doc = self.client.get('/api/appointments/booked-slots/', {
            'date': self.target_date, 'doctor': self.doctor.id, 'session': 'morning'
        }).data['booked_slots']
        self.assertIn(self.slot, booked_doc)

        # Patient 2 cannot book same slot while active
        self.client.force_authenticate(user=self.patient2_user)
        res_dup = self.client.post('/api/appointments/', {
            'doctor': self.doctor.id,
            'service': self.service.id,
            'appointment_date': self.target_date,
            'session': 'morning',
            'time_slot': self.slot,
        })
        self.assertEqual(res_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Patient 1 cancels -> slot is released immediately
        self.client.force_authenticate(user=self.patient1_user)
        res_cancel = self.client.post(f'/api/appointments/{app_id}/cancel/', {
            'cancellation_reason': 'Ban dot xuat'
        })
        self.assertEqual(res_cancel.status_code, status.HTTP_200_OK)

        booked_after = self.client.get('/api/appointments/booked-slots/', {
            'date': self.target_date, 'doctor': self.doctor.id, 'session': 'morning'
        }).data['booked_slots']
        self.assertNotIn(self.slot, booked_after)

        # Patient 2 can now book the freed slot
        self.client.force_authenticate(user=self.patient2_user)
        res_rebook = self.client.post('/api/appointments/', {
            'doctor': self.doctor.id,
            'service': self.service.id,
            'appointment_date': self.target_date,
            'session': 'morning',
            'time_slot': self.slot,
        })
        self.assertEqual(res_rebook.status_code, status.HTTP_201_CREATED)

    def test_slot_released_after_medical_record_and_payment_confirmed(self):
        # Patient 1 books slot
        self.client.force_authenticate(user=self.patient1_user)
        res = self.client.post('/api/appointments/', {
            'doctor': self.doctor.id,
            'service': self.service.id,
            'appointment_date': self.target_date,
            'session': 'morning',
            'time_slot': self.slot,
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        app_id = res.data['id']

        # Receptionist checks in patient
        self.client.force_authenticate(user=self.recep_user)
        res_checkin = self.client.post(f'/api/appointments/{app_id}/check-in/')
        self.assertEqual(res_checkin.status_code, status.HTTP_200_OK)

        # Doctor saves & updates medical record (auto-creates pending invoice)
        self.client.force_authenticate(user=self.doctor_user)
        res_med = self.client.post('/api/medical/records/', {
            'appointment': app_id,
            'diagnosis': 'Sau rang',
            'treatment_performed': 'Tram rang',
        })
        self.assertEqual(res_med.status_code, status.HTTP_201_CREATED)
        med_id = MedicalRecord.objects.get(appointment_id=app_id).id

        res_med_update = self.client.patch(f'/api/medical/records/{med_id}/', {
            'notes': 'Tai kham sau 6 thang',
        })
        self.assertEqual(res_med_update.status_code, status.HTTP_200_OK)

        # Before payment is confirmed, slot is still held
        booked_before_pay = self.client.get('/api/appointments/booked-slots/', {
            'date': self.target_date, 'doctor': self.doctor.id, 'session': 'morning'
        }).data['booked_slots']
        self.assertIn(self.slot, booked_before_pay)

        # Receptionist confirms payment -> slot is freed immediately
        invoice = Invoice.objects.get(appointment_id=app_id)
        self.client.force_authenticate(user=self.recep_user)
        res_pay = self.client.post(f'/api/invoices/{invoice.id}/confirm-payment/', {
            'payment_method': 'cash'
        })
        self.assertEqual(res_pay.status_code, status.HTTP_200_OK)

        booked_after_pay = self.client.get('/api/appointments/booked-slots/', {
            'date': self.target_date, 'doctor': self.doctor.id, 'session': 'morning'
        }).data['booked_slots']
        self.assertNotIn(self.slot, booked_after_pay)

        # Another patient can now book that exact same slot
        self.client.force_authenticate(user=self.patient2_user)
        res_rebook = self.client.post('/api/appointments/', {
            'doctor': self.doctor.id,
            'service': self.service.id,
            'appointment_date': self.target_date,
            'session': 'morning',
            'time_slot': self.slot,
        })
        self.assertEqual(res_rebook.status_code, status.HTTP_201_CREATED)

    def test_admin_dashboard_and_chatbot_endpoints(self):
        # Book an appointment today
        self.client.force_authenticate(user=self.patient1_user)
        self.client.post('/api/appointments/', {
            'doctor': self.doctor.id,
            'service': self.service.id,
            'appointment_date': self.today_str,
            'session': 'morning',
            'time_slot': self.slot,
        })

        # Admin checks dashboard stats
        self.client.force_authenticate(user=self.admin_user)
        res_dash = self.client.get('/api/stats/dashboard/')
        self.assertEqual(res_dash.status_code, status.HTTP_200_OK)
        self.assertEqual(res_dash.data['overview']['total_appointments'], 1)
        self.assertEqual(res_dash.data['today']['total'], 1)
        self.assertEqual(len(res_dash.data['recent_appointments']), 1)

        # Ensure doctor schedule today exists so chatbot reports live free/booked slots
        DoctorSchedule.objects.get_or_create(
            doctor=self.doctor, date=date.today(),
            defaults={'session': 'full', 'status': 'approved'}
        )

        # Chatbot answers pricing, live doctor schedule/slot availability, and refuses out-of-domain questions
        self.client.force_authenticate(user=None)
        res_chat1 = self.client.post('/api/chatbot/chat/', {'message': 'Bảng giá dịch vụ phòng khám?'})
        self.assertEqual(res_chat1.status_code, status.HTTP_200_OK)
        self.assertIn('200,000đ', res_chat1.data['message'])

        res_chat2 = self.client.post('/api/chatbot/', {'message': 'Hôm nay có bác sĩ nào trực, đã kín lịch chưa?'})
        self.assertEqual(res_chat2.status_code, status.HTTP_200_OK)
        self.assertIn('Minh Nguyen', res_chat2.data['message'])
        self.assertIn('15/16', res_chat2.data['message'])

        res_chat3 = self.client.post('/api/chatbot/chat/', {'message': 'Thời tiết hôm nay thế nào?'})
        self.assertEqual(res_chat3.status_code, status.HTTP_200_OK)
        self.assertIn('quy định của phòng khám', res_chat3.data['message'])

    def test_doctor_leave_and_receptionist_reassign_doctor(self):
        # Doctor 1 & Doctor 2 register morning shift today
        self.client.force_authenticate(user=self.doctor_user)
        res_s1 = self.client.post('/api/schedules/', {'date': self.today_str, 'session': 'full'})
        self.assertIn(res_s1.status_code, [status.HTTP_200_OK, status.HTTP_201_CREATED])
        sched1_id = res_s1.data['id']

        self.client.force_authenticate(user=self.doctor2_user)
        res_s2 = self.client.post('/api/schedules/', {'date': self.today_str, 'session': 'morning'})
        self.assertIn(res_s2.status_code, [status.HTTP_200_OK, status.HTTP_201_CREATED])

        # Patient 1 books morning slot with Doctor 1
        self.client.force_authenticate(user=self.patient1_user)
        res_app = self.client.post('/api/appointments/', {
            'doctor': self.doctor.id,
            'service': self.service.id,
            'appointment_date': self.today_str,
            'session': 'morning',
            'time_slot': self.slot,
        })
        self.assertEqual(res_app.status_code, status.HTTP_201_CREATED)
        app_id = res_app.data['id']

        # Doctor 1 reports unexpected leave
        self.client.force_authenticate(user=self.doctor_user)
        res_leave = self.client.post(f'/api/schedules/{sched1_id}/report-leave/', {
            'note': 'Viec gia dinh dot xuat'
        })
        self.assertEqual(res_leave.status_code, status.HTTP_200_OK)
        self.assertEqual(res_leave.data['status'], 'cancelled')

        # Receptionist sees warning flag and fetches available on-duty doctors
        self.client.force_authenticate(user=self.recep_user)
        app_detail = self.client.get(f'/api/appointments/{app_id}/').data
        self.assertTrue(app_detail['needs_doctor_reassignment'])

        avail_res = self.client.get(f'/api/appointments/{app_id}/available-doctors/')
        self.assertEqual(avail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(avail_res.data['doctors']), 1)
        self.assertEqual(avail_res.data['doctors'][0]['doctor_id'], self.doctor2.id)
        self.assertTrue(avail_res.data['doctors'][0]['can_assign'])

        # Receptionist reassigns appointment to Doctor 2
        reassign_res = self.client.post(f'/api/appointments/{app_id}/reassign-doctor/', {
            'doctor_id': self.doctor2.id,
            'reason': 'Benh nhan dong y chuyen sang BS Lan'
        })
        self.assertEqual(reassign_res.status_code, status.HTTP_200_OK)
        self.assertEqual(reassign_res.data['doctor'], self.doctor2.id)
        self.assertFalse(reassign_res.data['needs_doctor_reassignment'])

        # Doctor 2's slot is now locked; Doctor 1 is on leave so his slots show unavailable, and auto-mode sees slot locked
        res_doc2_slots = self.client.get('/api/appointments/booked-slots/', {
            'date': self.today_str, 'doctor': self.doctor2.id, 'session': 'morning'
        }).data
        res_doc1_slots = self.client.get('/api/appointments/booked-slots/', {
            'date': self.today_str, 'doctor': self.doctor.id, 'session': 'morning'
        }).data
        res_auto_slots = self.client.get('/api/appointments/booked-slots/', {
            'date': self.today_str, 'doctor': 'auto', 'session': 'morning'
        }).data
        self.assertIn(self.slot, res_doc2_slots['booked_slots'])
        self.assertTrue(res_doc1_slots['doctor_unavailable'])
        self.assertIn(self.slot, res_auto_slots['booked_slots'])

        # Once Doctor 2 completes medical record & Receptionist confirms payment, slot opens again
        self.client.force_authenticate(user=self.doctor2_user)
        self.client.post('/api/medical/records/', {
            'appointment': app_id,
            'diagnosis': 'Viem nuou',
            'treatment_performed': 'Cao voi rang',
        })
        inv = Invoice.objects.get(appointment_id=app_id)
        self.client.force_authenticate(user=self.recep_user)
        self.client.post(f'/api/invoices/{inv.id}/confirm-payment/', {'payment_method': 'cash'})

        res_doc2_after = self.client.get('/api/appointments/booked-slots/', {
            'date': self.today_str, 'doctor': self.doctor2.id, 'session': 'morning'
        }).data
        self.assertNotIn(self.slot, res_doc2_after['booked_slots'])
