from django.test import TestCase
from apps.accounts.serializers import UserCreateSerializer


class AccountSerializerTests(TestCase):
    def test_weak_password_rejected_by_user_create_serializer(self):
        ser = UserCreateSerializer(data={
            "username": "weakuser", "email": "weak@apexbank.io",
            "full_name": "Weak User", "password": "123", "primary_role": "FRAUD_ANALYST",
        })
        self.assertFalse(ser.is_valid())
        self.assertIn("password", ser.errors)
