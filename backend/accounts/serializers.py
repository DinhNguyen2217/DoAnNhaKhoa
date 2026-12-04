from datetime import date
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import User


def _compute_age(dob):
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    role_display = serializers.SerializerMethodField()
    gender = serializers.SerializerMethodField()
    gender_display = serializers.SerializerMethodField()
    date_of_birth = serializers.SerializerMethodField()
    age = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    patient_info = serializers.SerializerMethodField()
    doctor_info = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'full_name',
            'role', 'role_display', 'phone', 'address', 'avatar',
            'date_of_birth', 'age', 'gender', 'gender_display',
            'patient_info', 'doctor_info',
            'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username

    def get_role_display(self, obj):
        labels = {
            'admin': 'Quản trị viên (Admin)',
            'receptionist': 'Nhân viên Lễ tân',
            'doctor': 'Bác sĩ chuyên khoa',
            'patient': 'Bệnh nhân',
        }
        return labels.get(obj.role, obj.get_role_display())

    def _get_dob(self, obj):
        if obj.date_of_birth:
            return obj.date_of_birth
        if obj.role == 'patient' and hasattr(obj, 'patient_profile') and obj.patient_profile.date_of_birth:
            return obj.patient_profile.date_of_birth
        return None

    def get_date_of_birth(self, obj):
        dob = self._get_dob(obj)
        return dob.isoformat() if dob else None

    def get_age(self, obj):
        return _compute_age(self._get_dob(obj))

    def get_gender(self, obj):
        if obj.gender:
            return obj.gender
        if obj.role == 'patient' and hasattr(obj, 'patient_profile') and obj.patient_profile.gender:
            return obj.patient_profile.gender
        return ''

    def get_gender_display(self, obj):
        g = self.get_gender(obj)
        return {'M': 'Nam', 'F': 'Nữ', 'O': 'Khác'}.get(g, 'Chưa cập nhật')

    def get_avatar(self, obj):
        img = obj.avatar
        if not img and obj.role == 'doctor' and hasattr(obj, 'doctor_profile') and obj.doctor_profile.avatar:
            img = obj.doctor_profile.avatar
        if img:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(img.url)
            return img.url
        return None

    def get_patient_info(self, obj):
        if obj.role != 'patient' or not hasattr(obj, 'patient_profile'):
            return None
        p = obj.patient_profile
        return {
            'id': p.id,
            'blood_type': p.blood_type,
            'allergies': p.allergies,
            'medical_history': p.medical_history,
        }

    def get_doctor_info(self, obj):
        if obj.role != 'doctor' or not hasattr(obj, 'doctor_profile'):
            return None
        d = obj.doctor_profile
        return {
            'id': d.id,
            'specialty': d.specialty,
            'experience_years': d.experience_years,
            'consultation_fee': float(d.consultation_fee),
            'description': d.description,
        }


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    avatar = serializers.ImageField(required=False, allow_null=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=['M', 'F', 'O', ''], required=False, allow_blank=True)

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'password', 'confirm_password', 'role', 'phone', 'address',
            'avatar', 'date_of_birth', 'gender',
        ]

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('Tên đăng nhập đã tồn tại.')
        return value

    def validate(self, data):
        confirm = data.pop('confirm_password', None)
        if confirm is not None and confirm != '' and data['password'] != confirm:
            raise serializers.ValidationError({'confirm_password': 'Mật khẩu không khớp.'})
        return data

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(required=False, allow_null=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=['M', 'F', 'O', ''], required=False, allow_blank=True)

    class Meta:
        model = User
        fields = [
            'email', 'first_name', 'last_name', 'phone', 'address',
            'avatar', 'date_of_birth', 'gender', 'is_active', 'role',
        ]


class SelfProfileUpdateSerializer(serializers.ModelSerializer):
    """Cập nhật thông tin cá nhân của người dùng đang đăng nhập (không cho phép tự sửa role/is_active)."""
    avatar = serializers.ImageField(required=False, allow_null=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=['M', 'F', 'O', ''], required=False, allow_blank=True)
    allergies = serializers.CharField(required=False, allow_blank=True, write_only=True)
    medical_history = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = User
        fields = [
            'email', 'first_name', 'last_name', 'phone', 'address',
            'avatar', 'date_of_birth', 'gender',
            'allergies', 'medical_history',
        ]

    def update(self, instance, validated_data):
        allergies = validated_data.pop('allergies', None)
        medical_history = validated_data.pop('medical_history', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Đồng bộ ngày sinh, giới tính & tiền sử sang hồ sơ Bệnh nhân nếu là bệnh nhân
        if instance.role == 'patient':
            from patients.models import Patient
            patient, _ = Patient.objects.get_or_create(user=instance)
            if 'date_of_birth' in validated_data:
                patient.date_of_birth = instance.date_of_birth
            if 'gender' in validated_data:
                patient.gender = instance.gender
            if allergies is not None:
                patient.allergies = allergies
            if medical_history is not None:
                patient.medical_history = medical_history
            patient.save()

        # Đồng bộ ảnh đại diện sang hồ sơ Bác sĩ nếu là bác sĩ
        if instance.role == 'doctor' and 'avatar' in validated_data and validated_data.get('avatar'):
            if hasattr(instance, 'doctor_profile'):
                instance.doctor_profile.avatar = instance.avatar
                instance.doctor_profile.save(update_fields=['avatar'])

        return instance


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Tên đăng nhập hoặc mật khẩu không đúng.')
        if not user.is_active:
            raise serializers.ValidationError('Tài khoản đã bị vô hiệu hóa.')
        refresh = RefreshToken.for_user(user)
        return {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user, context=self.context).data,
        }


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Mật khẩu mới không khớp.'})
        return data


class PatientRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=['M', 'F', 'O', ''], required=False, allow_blank=True)
    allergies = serializers.CharField(required=False, allow_blank=True, write_only=True)
    medical_history = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'password', 'confirm_password', 'phone', 'address',
            'date_of_birth', 'gender', 'allergies', 'medical_history',
        ]

    def validate(self, data):
        confirm = data.pop('confirm_password', None)
        if confirm is not None and confirm != '' and data['password'] != confirm:
            raise serializers.ValidationError({'confirm_password': 'Mật khẩu xác nhận không khớp.'})
        return data

    def create(self, validated_data):
        from patients.models import Patient

        allergies = validated_data.pop('allergies', '')
        medical_history = validated_data.pop('medical_history', '')
        password = validated_data.pop('password')
        user = User(**validated_data, role='patient')
        user.set_password(password)
        user.save()

        Patient.objects.get_or_create(
            user=user,
            defaults={
                'date_of_birth': user.date_of_birth,
                'gender': user.gender,
                'allergies': allergies,
                'medical_history': medical_history,
            }
        )
        return user
