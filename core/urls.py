"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts.views import home
from core.views import assetlinks, healthz
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path('healthz/', healthz, name='healthz'),
    path('.well-known/assetlinks.json', assetlinks, name='assetlinks'),
    path('admin/', admin.site.urls),

    # API Endpoints & Docs (must be above <slug:variant>/)
    path('api/', include('api.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/swagger/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/docs/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    path('', include('web.urls')),
    path('', home, name='home'),
    path('<slug:variant>/', home, name='variant_home'),
    path('<slug:variant>/', include('web.urls')),
    path('accounts/', include('accounts.urls')),
    path('accounts/', include('allauth.urls')),
    path('interactions/', include('interactions.urls')),
]

# Always serve local media in development.
# In production with CLOUDINARY_URL set, Cloudinary handles media delivery directly.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
