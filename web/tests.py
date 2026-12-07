from django.test import Client, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import Profile, User


@override_settings(
    ALLOWED_HOSTS=['*'],
    SECURE_SSL_REDIRECT=False,
    APP_VARIANT_DOMAINS={
        'hiv_plus': ['getloveplus.online'],
        'general': ['lovebyte.online'],
    },
)
class LegalAndDeletionPagesTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_getloveplus_data_deletion_branding_isolated(self):
        response = self.client.get('/data-deletion/', HTTP_HOST='getloveplus.online')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')
        self.assertIn('GetLovePlus', html)
        self.assertIn('support@getloveplus.online', html)
        self.assertNotIn('LoveByte', html)
        self.assertNotIn('support@lovebyte.online', html)

    def test_lovebyte_data_deletion_branding_isolated(self):
        response = self.client.get('/data-deletion/', HTTP_HOST='lovebyte.online')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')
        self.assertIn('LoveByte', html)
        self.assertIn('support@lovebyte.online', html)
        self.assertNotIn('GetLovePlus', html)
        self.assertNotIn('support@getloveplus.online', html)

    def test_privacy_and_terms_include_variant_brand_name(self):
        for path in ('/privacy-policy/', '/terms/'):
            resp_plus = self.client.get(path, HTTP_HOST='getloveplus.online')
            self.assertEqual(resp_plus.status_code, 200)
            self.assertIn('GetLovePlus', resp_plus.content.decode('utf-8'))

            resp_byte = self.client.get(path, HTTP_HOST='lovebyte.online')
            self.assertEqual(resp_byte.status_code, 200)
            self.assertIn('LoveByte', resp_byte.content.decode('utf-8'))

    def test_incomplete_profile_can_access_data_deletion_page(self):
        user = User.objects.create_user(phone_number='+27820001111')
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.is_complete = False
        profile.save()

        self.client.force_login(user)
        response = self.client.get('/data-deletion/', HTTP_HOST='getloveplus.online')
        self.assertEqual(response.status_code, 200)

    def test_api_delete_current_user(self):
        user = User.objects.create_user(phone_number='+27820002222')
        api_client = APIClient()
        api_client.force_authenticate(user=user)

        response = api_client.delete(reverse('current-user'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(id=user.id).exists())
