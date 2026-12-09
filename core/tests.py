import os
from unittest.mock import patch

from django.db import OperationalError
from django.test import Client, TestCase, override_settings

from accounts.models import Profile, User
from core.settings import configure_sentry


@override_settings(
    ALLOWED_HOSTS=['*'],
    SECURE_SSL_REDIRECT=False,
    APP_VARIANT_DOMAINS={
        'hiv_plus': ['getloveplus.online', 'loveplus.online'],
        'general': ['lovebyte.online'],
    },
)
class HealthCheckEndpointTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_healthz_returns_200_for_both_domains_without_session_cookie(self):
        for host in ('getloveplus.online', 'loveplus.online', 'lovebyte.online'):
            response = self.client.get('/healthz/', HTTP_HOST=host)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.json(),
                {'status': 'healthy', 'database': 'connected'},
            )
            self.assertIn('no-store', response.headers.get('Cache-Control', ''))
            self.assertNotIn('sessionid', response.cookies)

    def test_healthz_supports_head_and_rejects_post(self):
        head_response = self.client.head('/healthz/', HTTP_HOST='lovebyte.online')
        self.assertEqual(head_response.status_code, 200)

        post_response = self.client.post('/healthz/', HTTP_HOST='lovebyte.online')
        self.assertEqual(post_response.status_code, 405)

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_healthz_exempt_from_ssl_redirect(self):
        response = self.client.get('/healthz/', HTTP_HOST='127.0.0.1')
        self.assertEqual(response.status_code, 200)

    def test_healthz_not_blocked_by_incomplete_profile(self):
        user = User.objects.create_user(phone_number='+27820003333')
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.is_complete = False
        profile.save()

        self.client.force_login(user)
        response = self.client.get('/healthz/', HTTP_HOST='getloveplus.online')
        self.assertEqual(response.status_code, 200)

    def test_healthz_returns_503_without_details_when_database_fails(self):
        with patch('core.views.connection.cursor', side_effect=OperationalError('secret db host failed')):
            response = self.client.get('/healthz/', HTTP_HOST='lovebyte.online')

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {'status': 'unhealthy', 'database': 'unavailable'},
        )
        self.assertNotIn('secret db host failed', response.content.decode('utf-8'))


class SentryConfigurationTests(TestCase):
    def test_configure_sentry_skips_when_dsn_missing(self):
        with patch.dict(
            os.environ,
            {'SENTRY_DSN': '', 'SENTRY_ENABLE_IN_TESTS': 'true'},
            clear=False,
        ):
            self.assertFalse(configure_sentry())

    def test_configure_sentry_initializes_with_minimized_data_collection(self):
        with patch.dict(
            os.environ,
            {'SENTRY_DSN': 'https://public@example.invalid/1', 'SENTRY_ENABLE_IN_TESTS': 'true'},
            clear=False,
        ):
            os.environ.pop('SENTRY_ENVIRONMENT', None)
            with patch('core.settings.DEBUG', False):
                with patch('sentry_sdk.init') as mock_init:
                    self.assertTrue(configure_sentry())

        mock_init.assert_called_once()
        kwargs = mock_init.call_args.kwargs
        self.assertEqual(kwargs['dsn'], 'https://public@example.invalid/1')
        self.assertEqual(kwargs['environment'], 'production')
        self.assertEqual(kwargs['traces_sample_rate'], 0.1)
        dc = kwargs['data_collection']
        self.assertFalse(dc['user_info'])
        self.assertEqual(dc['cookies'], {'mode': 'off'})
        self.assertEqual(dc['http_headers'], {'request': {'mode': 'off'}})
        self.assertEqual(dc['http_bodies'], [])
        self.assertEqual(dc['url_query_params'], {'mode': 'off'})
        self.assertFalse(dc['database_query_data'])
        self.assertFalse(dc['stack_frame_variables'])

    def test_configure_sentry_uses_full_tracing_in_debug_mode(self):
        with patch.dict(
            os.environ,
            {'SENTRY_DSN': 'https://public@example.invalid/1', 'SENTRY_ENABLE_IN_TESTS': 'true'},
            clear=False,
        ):
            os.environ.pop('SENTRY_ENVIRONMENT', None)
            with patch('core.settings.DEBUG', True):
                with patch('sentry_sdk.init') as mock_init:
                    self.assertTrue(configure_sentry())

        kwargs = mock_init.call_args.kwargs
        self.assertEqual(kwargs['environment'], 'development')
        self.assertEqual(kwargs['traces_sample_rate'], 1.0)


@override_settings(
    ALLOWED_HOSTS=['*'],
    SECURE_SSL_REDIRECT=False,
    APP_VARIANT_DOMAINS={
        'hiv_plus': ['getloveplus.online', 'www.getloveplus.online', 'loveplus.online'],
        'general': ['lovebyte.online', 'www.lovebyte.online'],
    },
)
class AssetLinksEndpointTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_assetlinks_returns_expected_json_for_lovebyte(self):
        expected = [
            {
                'relation': [
                    'delegate_permission/common.handle_all_urls',
                    'delegate_permission/common.get_login_creds',
                ],
                'target': {
                    'namespace': 'android_app',
                    'package_name': 'com.dating.diversehearts',
                    'sha256_cert_fingerprints': [
                        'FF:27:27:7E:A7:24:09:E0:12:9D:B0:9F:B6:5B:01:5E:B7:13:97:8B:D5:DF:6C:9A:5E:45:B9:C1:AE:6B:2E:B5',
                        '29:87:07:5E:2B:14:01:F2:A3:BB:09:50:4E:88:DA:65:F3:00:4D:7F:93:D4:69:C7:A6:78:AF:89:6C:6A:D0:3B',
                        'C9:CB:2C:8E:E4:3F:84:CE:42:94:7F:02:BD:30:2D:CE:4F:10:72:4C:77:A9:53:0D:6D:14:AD:D6:1A:32:08:71',
                    ],
                },
            }
        ]

        for host in ('lovebyte.online', 'www.lovebyte.online'):
            response = self.client.get('/.well-known/assetlinks.json', HTTP_HOST=host)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/json')
            self.assertEqual(response.json(), expected)
            self.assertNotIn('sessionid', response.cookies)

    def test_assetlinks_returns_expected_json_for_getloveplus(self):
        expected = [
            {
                'relation': [
                    'delegate_permission/common.handle_all_urls',
                    'delegate_permission/common.get_login_creds',
                ],
                'target': {
                    'namespace': 'android_app',
                    'package_name': 'com.dating.hivplus',
                    'sha256_cert_fingerprints': [
                        '21:3D:4B:C3:67:00:B7:E9:F7:B0:42:39:23:E3:97:47:4B:31:89:2D:49:70:D0:CB:65:A5:E1:9D:98:A7:DB:2D',
                        'F5:27:EA:71:FB:A5:B8:DE:CD:C6:81:F7:8B:D3:0B:39:83:FF:10:6E:D2:E5:D8:90:E9:E1:37:A7:DA:A8:8A:56',
                        'F2:9C:0F:FF:48:F9:2F:63:AC:EB:BF:C5:D3:70:11:19:9D:F4:6E:B0:3C:71:93:29:94:A6:BD:C4:48:BF:F7:4B',
                    ],
                },
            }
        ]

        for host in ('getloveplus.online', 'www.getloveplus.online', 'loveplus.online'):
            response = self.client.get('/.well-known/assetlinks.json', HTTP_HOST=host)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/json')
            self.assertEqual(response.json(), expected)
            self.assertNotIn('sessionid', response.cookies)

    def test_assetlinks_supports_head_and_rejects_post(self):
        head_response = self.client.head('/.well-known/assetlinks.json', HTTP_HOST='lovebyte.online')
        self.assertEqual(head_response.status_code, 200)

        post_response = self.client.post('/.well-known/assetlinks.json', HTTP_HOST='lovebyte.online')
        self.assertEqual(post_response.status_code, 405)

    @override_settings(ANDROID_ASSETLINKS_BY_VARIANT={})
    def test_assetlinks_returns_404_when_variant_not_configured(self):
        response = self.client.get('/.well-known/assetlinks.json', HTTP_HOST='getloveplus.online')
        self.assertEqual(response.status_code, 404)

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_assetlinks_exempt_from_ssl_redirect(self):
        response = self.client.get('/.well-known/assetlinks.json', HTTP_HOST='lovebyte.online')
        self.assertEqual(response.status_code, 200)

    def test_assetlinks_not_blocked_by_incomplete_profile(self):
        user = User.objects.create_user(phone_number='+27820004444')
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.is_complete = False
        profile.save()

        self.client.force_login(user)
        response = self.client.get('/.well-known/assetlinks.json', HTTP_HOST='lovebyte.online')
        self.assertEqual(response.status_code, 200)
