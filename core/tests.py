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
