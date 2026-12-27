from django.urls import path

from apps.developer_api import views

urlpatterns = [
    path("developer/api-keys/", views.api_keys, name="api-keys"),
    path("developer/api-keys/<uuid:key_id>/", views.revoke_api_key, name="api-keys-revoke"),
]
