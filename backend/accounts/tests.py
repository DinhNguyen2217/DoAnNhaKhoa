import io
from datetime import date
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from doctors.models import Doctor
from patients.models import Patient


def _make_test_image(name='avatar.png'):
    buf = io.BytesIO()
    img = Image.new('RGB', (16, 16), color=(0, 120, 215))
    img.save(buf, format='PNG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/png')


class AccountsAndProfileTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username='admin_acc', password='Password123!', role='admin',
            first_name='Admin', last_name='Test'
        )
        self.patient_user = User.objects.create_user(
            username='pat_acc', password='Password123!', role='patient',
            first_name='An', last_name='Nguyen', phone='0901112222', email='an@test.com'
        )
        self.patient = Patient.objects.create(user=self.patient_user)

        self.doctor_user = User.objects.create_user(
            username='doc_acc', password='Password123!', role='doctor',
            first_name='Minh', last_name='Tran', phone='0903334444'
        )
        self.doctor = Doctor.objects.create(
            user=self.doctor_user, specialty='Chinh nha', experience_years=6, consultation_fee=200000
        )

    def test_admin_can_create_receptionist_without_confirm_password(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.post('/api/auth/users/', {
            'username': 'letan_moi',
            'password': 'Password123!',
            'role': 'receptionist',
            'first_name': 'Nguyen Thi',
            'last_name': 'Lan',
            'phone': '0905123456',
            'email': 'lan@nhakhoa.com',
            'gender': 'F',
            'date_of_birth': '1998-05-10',
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['role'], 'receptionist')
        self.assertEqual(res.data['role_display'], 'Nhân viên Lễ tân')
        self.assertEqual(res.data['gender_display'], 'Nữ')
        self.assertIsNotNone(res.data['age'])

    def test_patient_receptionist_doctor_profile_view_and_avatar_update(self):
        # 1. Patient updates DOB, gender, allergies & uploads avatar
        self.client.force_authenticate(user=self.patient_user)
        res_pat = self.client.patch('/api/auth/profile/', {
            'date_of_birth': '2000-01-15',
            'gender': 'M',
            'phone': '0909888777',
            'allergies': 'Penicillin',
            'avatar': _make_test_image('pat.png'),
            'role': 'admin',  # must be ignored by SelfProfileUpdateSerializer
        }, format='multipart')
        self.assertEqual(res_pat.status_code, status.HTTP_200_OK)
        self.assertEqual(res_pat.data['role'], 'patient')
        self.assertEqual(res_pat.data['gender_display'], 'Nam')
        self.assertIsNotNone(res_pat.data['age'])
        self.assertIsNotNone(res_pat.data['avatar'])
        self.assertEqual(res_pat.data['patient_info']['allergies'], 'Penicillin')

        # 2. Receptionist checks profile & sees position "Nhân viên Lễ tân"
        recep = User.objects.create_user(
            username='recep_acc', password='Password123!', role='receptionist',
            first_name='Nguyen Thi', last_name='Lan', date_of_birth=date(1996, 3, 20), gender='F'
        )
        self.client.force_authenticate(user=recep)
        res_rec = self.client.get('/api/auth/profile/')
        self.assertEqual(res_rec.status_code, status.HTTP_200_OK)
        self.assertEqual(res_rec.data['role_display'], 'Nhân viên Lễ tân')
        self.assertEqual(res_rec.data['gender_display'], 'Nữ')
        self.assertIsNotNone(res_rec.data['age'])

        # 3. Doctor uploads avatar via profile -> syncs to Doctor.avatar
        self.client.force_authenticate(user=self.doctor_user)
        res_doc = self.client.patch('/api/auth/profile/', {
            'avatar': _make_test_image('doc.png'),
            'date_of_birth': '1990-08-01',
            'gender': 'M',
        }, format='multipart')
        self.assertEqual(res_doc.status_code, status.HTTP_200_OK)
        self.doctor.refresh_from_db()
        self.assertTrue(bool(self.doctor.avatar))
        self.assertEqual(res_doc.data['doctor_info']['specialty'], 'Chinh nha')
