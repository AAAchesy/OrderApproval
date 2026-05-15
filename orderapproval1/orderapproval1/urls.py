"""
URL configuration for orderapproval1 project.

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
from django.urls import path
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    # API endpoints used by frontend
    path('api/register/', views.register_view),
    path('api/login/', views.login_view),
    path('api/logout/', views.logout_view),
    path('api/modules/', views.modules_view),
    path('api/orders/', views.orders_list),
    # upload must be BEFORE <str:order_id> to avoid "upload" being captured as order_id
    path('api/orders/upload/', views.upload_file),
    # update order (sales modify and resubmit) must be before the <order_id> pattern
    path('api/orders/update/', views.update_order_view),
    path('api/orders/<str:order_id>/', views.order_detail),
    path('api/order/action/', views.order_action),
    # get CSRF token for file uploads
    path('api/csrf-token/', views.csrf_token_view),
    # developer helper to import orders_data.json into DB (POST, staff only)
    path('api/import_orders/', views.import_orders_view),
    # temporary helper to set current user's role
    path('api/set_role/', views.set_role_view),
]

# serve media files in development
from django.conf import settings
from django.conf.urls.static import static
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

