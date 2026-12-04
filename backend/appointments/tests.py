from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import User
from doctors.models import Doctor
from patients.models import Patient
from services.models import Service
from medical.models import MedicalRecord
from invoices.models import Invoice


class TimeSlotAvailabilityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.target_date = (date.today() + timedelta(days=1)).isoformat()
        self.slot = '09:00 - 09:30'

        # Create users & profiles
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
            name='Kham tong quat',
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

        # Slot must be locked for both named doctor and auto mode
        booked_doc = self.client.get('/api/appointments/booked-slots/', {
            'date': self.target_date, 'doctor': self.doctor.id, 'session': 'morning'
        }).data['booked_slots']
        booked_auto = self.client.get('/api/appointments/booked-slots/', {
            'date': self.target_date, 'doctor': 'auto', 'session': 'morning'
        }).data['booked_slots']
        self.assertIn(self.slot, booked_doc)
        self.assertIn(self.slot, booked_auto)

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

        # Doctor saves medical record (auto-creates pending invoice)
        self.client.force_authenticate(user=self.doctor_user)
        res_med = self.client.post('/api/medical/records/', {
            'appointment': app_id,
            'diagnosis': 'Sau rang',
            'treatment_performed': 'Tram rang',
        })
        self.assertEqual(res_med.status_code, status.HTTP_201_CREATED)
        med_id = MedicalRecord.objects.get(appointment_id=app_id).id

        # Doctor updates medical record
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
        booked_auto_after_pay = self.client.get('/api/appointments/booked-slots/', {
            'date': self.target_date, 'doctor': 'auto', 'session': 'morning'
        }).data['booked_slots']
        self.assertNotIn(self.slot, booked_after_pay)
        self.assertNotIn(self.slot, booked_auto_after_pay)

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
