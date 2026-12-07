from django.urls import re_path
from .consumers import BookingLocationConsumer
websocket_urlpatterns = [
    re_path(r"ws/bookings/(?P<booking_id>\d+)/locations/$", BookingLocationConsumer.as_asgi()),
]
