import json
from channels.generic.websocket import AsyncWebsocketConsumer

class BookingLocationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.booking_id = self.scope["url_route"]["kwargs"]["booking_id"]
        self.group_name = f"booking_{self.booking_id}"
        user = self.scope.get("user")
        if not user or user.is_anonymous:
            await self.close(); return
        # API access is participant-protected; production should also enforce participant
        # membership here before accepting the socket.
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def location_update(self, event):
        await self.send(text_data=json.dumps(event["payload"]))
