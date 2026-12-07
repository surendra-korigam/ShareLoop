
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Booking


class BookingLocationConsumer(AsyncWebsocketConsumer):

    @database_sync_to_async
    def is_booking_participant(self, booking_id, user):
        return Booking.objects.filter(
            id=booking_id
        ).filter(
            borrower=user
        ).exists() or Booking.objects.filter(
            id=booking_id,
            owner=user
        ).exists()

    async def connect(self):
        self.booking_id = self.scope["url_route"]["kwargs"]["booking_id"]
        self.group_name = f"booking_{self.booking_id}"

        user = self.scope.get("user")

        if not user or user.is_anonymous:
            await self.close()
            return

        if not await self.is_booking_participant(self.booking_id, user):
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )

    async def location_update(self, event):
        await self.send(
            text_data=json.dumps(event["payload"])
        )
