from django.db import IntegrityError
from django.test import TestCase
from apps.institutions.models import Institution
from apps.transactions.models import Customer


class LeadSchemaConstraintTests(TestCase):
    def test_customer_unique_per_institution(self):
        inst = Institution.objects.create(name="SchemaTestBank", code="STB01", contact_email="ops@stb.io")
        Customer.objects.create(institution=inst, customer_id="C-01")
        with self.assertRaises(IntegrityError):
            Customer.objects.create(institution=inst, customer_id="C-01")
