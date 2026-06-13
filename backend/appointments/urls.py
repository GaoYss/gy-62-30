from django.urls import path

from . import views


urlpatterns = [
    path("", views.appointments_collection),
    path("<int:pk>/", views.appointment_detail),
    path("<int:pk>/apply-extension/", views.appointment_apply_extension),
    path("<int:pk>/review-extension/", views.appointment_review_extension),
]
