from datetime import date
from decimal import Decimal
import secrets
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import (Category, Resource, Booking, Review, Notification, Transaction,
                     LocationSession, LocationUpdate, Dispute, SavedResource)
from .serializers import (RegisterSerializer, UserSerializer, CategorySerializer,
                          ResourceSerializer, BookingSerializer, ReviewSerializer,
                          NotificationSerializer, TransactionSerializer,
                          LocationUpdateSerializer, DisputeSerializer, ProfileSerializer)

def notify(user, message):
    Notification.objects.create(recipient=user, message=message)

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

class MeView(APIView):
    def get(self, request):
        profile = getattr(request.user, "profile", None)
        return Response({"user": UserSerializer(request.user).data,
                         "profile": ProfileSerializer(profile).data if profile else {}})
    def patch(self, request):
        profile = request.user.profile
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]

class ResourceViewSet(viewsets.ModelViewSet):
    serializer_class = ResourceSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get_queryset(self):
        qs = Resource.objects.select_related("owner", "category").order_by("-created_at")
        # Accepted bookings temporarily remove the item from public Explore.
        if self.action == "mine":
            qs = qs.filter(owner=self.request.user)
        elif not self.request.user.is_staff:
            qs = qs.filter(is_listed=True)
        q = self.request.query_params.get("q")
        category = self.request.query_params.get("category")
        if q:
            from django.db.models import Q
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if category:
            qs = qs.filter(category_id=category)
        return qs
    def perform_create(self, serializer): serializer.save(owner=self.request.user)
    def perform_update(self, serializer):
        if not self.request.user.is_staff and serializer.instance.owner_id != self.request.user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only the owner or an administrator can update this resource.")
        serializer.save()
    def perform_destroy(self, instance):
        if not self.request.user.is_staff and instance.owner_id != self.request.user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only the owner or an administrator can delete this resource.")
        instance.delete()
    @action(detail=False, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def mine(self, request):
        qs = Resource.objects.filter(owner=request.user).order_by("-created_at")
        return Response(self.get_serializer(qs, many=True).data)
    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def save_item(self, request, pk=None):
        resource = self.get_object()
        SavedResource.objects.get_or_create(user=request.user, resource=resource)
        return Response({"saved": True})

class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]
    def get_queryset(self):
        return Booking.objects.filter(borrower=self.request.user) | Booking.objects.filter(owner=self.request.user)
    def perform_create(self, serializer):
        resource = serializer.validated_data["resource"]
        days = (serializer.validated_data["end_date"] - serializer.validated_data["start_date"]).days + 1
        rate = Decimal("0.00") if resource.is_free else resource.daily_rate * days
        booking = serializer.save(
            borrower=self.request.user, owner=resource.owner,
            rental_total=rate, deposit_amount=resource.deposit,
        )
        notify(resource.owner, f"New booking request for {resource.title}.")
    def _participant(self, booking, user):
        if user.id not in [booking.owner_id, booking.borrower_id]:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You are not part of this booking.")
    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        if booking.owner_id != request.user.id or booking.status != "pending":
            return Response({"detail": "Only the owner can accept a pending request."}, status=400)
        if not booking.resource.available or not booking.resource.is_listed:
            return Response({"detail": "This item is no longer available."}, status=400)
        continue_sharing = request.data.get("continue_sharing")
        if not isinstance(continue_sharing, bool):
            return Response({"detail": "Please choose whether you want to continue sharing this resource after its return."}, status=400)
        booking.continue_sharing = continue_sharing
        booking.resource.is_listed = False
        booking.resource.save(update_fields=["is_listed", "updated_at"])
        booking.status = "accepted"
        booking.pickup_otp = f"{secrets.randbelow(900000)+100000}"
        booking.return_otp = f"{secrets.randbelow(900000)+100000}"
        booking.save()
        Transaction.objects.get_or_create(booking=booking, defaults={
            "amount": booking.rental_total, "commission": (booking.rental_total * Decimal("0.05")).quantize(Decimal("0.01"))
        })
        notify(booking.borrower, f"Your request for {booking.resource.title} was accepted.")
        return Response({"status": booking.status, "pickup_otp": booking.pickup_otp,
                         "return_otp": booking.return_otp,
                         "note": "Demo only: OTPs are shown here. Deliver privately in production."})
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        booking = self.get_object()
        if booking.owner_id != request.user.id or booking.status != "pending":
            return Response({"detail": "Only the owner can reject a pending request."}, status=400)
        booking.status = "rejected"; booking.save()
        notify(booking.borrower, f"Your request for {booking.resource.title} was rejected.")
        return Response({"status": booking.status})
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        if booking.status not in ["pending", "accepted"]:
            return Response({"detail": "This booking cannot be cancelled now."}, status=400)
        booking.status = "cancelled"; booking.save()
        if booking.status == "cancelled" and not booking.pickup_verified and booking.resource:
            booking.resource.available = True
            booking.resource.is_listed = True
            booking.resource.save(update_fields=["available", "is_listed", "updated_at"])
        notify(booking.owner if request.user == booking.borrower else booking.borrower, "A booking was cancelled.")
        return Response({"status": booking.status})
    @action(detail=True, methods=["post"], url_path="pickup-verify")
    def pickup_verify(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        if booking.status != "accepted" or not booking.pickup_otp or request.data.get("otp") != booking.pickup_otp:
            return Response({"detail": "Invalid OTP or booking state."}, status=400)
        if not booking.resource.available:
            return Response({"detail": "This item has already been marked as taken."}, status=400)
        booking.pickup_verified = True; booking.status = "active"; booking.save()
        booking.resource.available = False
        booking.resource.save(update_fields=["available", "updated_at"])
        notify(booking.owner, f"{booking.resource.title} has been picked up and is now unavailable.")
        notify(booking.borrower, f"Pickup confirmed for {booking.resource.title}.")
        return Response({"status": booking.status, "pickup_verified": True})
    @action(detail=True, methods=["post"], url_path="return-verify")
    def return_verify(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        if booking.status != "active" or request.data.get("otp") != booking.return_otp:
            return Response({"detail": "Invalid OTP or booking state."}, status=400)
        booking.return_verified = True; booking.status = "completed"; booking.save()
        if booking.continue_sharing:
            booking.resource.available = True
            booking.resource.is_listed = True
            booking.resource.save(update_fields=["available", "is_listed", "updated_at"])
            notify(booking.owner, f"{booking.resource.title} was returned and has been republished for sharing.")
        else:
            # Archive rather than hard-delete to preserve the booking history and audit trail.
            booking.resource.available = False
            booking.resource.is_listed = False
            booking.resource.save(update_fields=["available", "is_listed", "updated_at"])
            notify(booking.owner, f"{booking.resource.title} was returned and archived from public listings.")
        notify(booking.borrower, f"{booking.resource.title} return was confirmed.")
        return Response({"status": booking.status, "return_verified": True,
                         "resource_relisted": booking.continue_sharing,
                         "resource_archived": not booking.continue_sharing})
    @action(detail=True, methods=["post"], url_path="start-tracking")
    def start_tracking(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        if booking.status not in ["accepted", "active"]:
            return Response({"detail": "Tracking is available only for an accepted or active booking."}, status=400)
        session, _ = LocationSession.objects.update_or_create(
            booking=booking, defaults={"shared_by": request.user, "active": True, "stopped_at": None})
        return Response({"active": session.active, "message": "Location sharing started with your consent."})
    @action(detail=True, methods=["post"], url_path="stop-tracking")
    def stop_tracking(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        session = get_object_or_404(LocationSession, booking=booking, active=True)
        if session.shared_by_id != request.user.id:
            return Response({"detail": "Only the person sharing location can stop it."}, status=403)
        session.active = False
        from django.utils import timezone
        session.stopped_at = timezone.now(); session.save()
        return Response({"active": False})
    @action(detail=True, methods=["post"], url_path="location")
    def location(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        session = get_object_or_404(LocationSession, booking=booking, active=True, shared_by=request.user)
        serializer = LocationUpdateSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        update = LocationUpdate.objects.create(session=session, **serializer.validated_data)
        payload = LocationUpdateSerializer(update).data
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(f"booking_{booking.id}", {"type": "location.update", "payload": payload})
        return Response(payload, status=201)
    @action(detail=True, methods=["get"], url_path="locations")
    def locations(self, request, pk=None):
        booking = self.get_object(); self._participant(booking, request.user)
        session = getattr(booking, "location_session", None)
        if not session: return Response({"active": False, "updates": []})
        latest = session.updates.order_by("-created_at")[:50]
        return Response({"active": session.active, "updates": LocationUpdateSerializer(latest, many=True).data})

class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    http_method_names = ["get", "post", "head", "options"]
    def get_queryset(self): return Review.objects.filter(reviewee_id=self.request.query_params.get("user", self.request.user.id))
    def perform_create(self, serializer): serializer.save(reviewer=self.request.user)

class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    def get_queryset(self): return Notification.objects.filter(recipient=self.request.user).order_by("-created_at")
    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        item = self.get_object(); item.is_read = True; item.save(update_fields=["is_read"])
        return Response({"is_read": True})

class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TransactionSerializer
    def get_queryset(self):
        return Transaction.objects.filter(booking__borrower=self.request.user) | Transaction.objects.filter(booking__owner=self.request.user)
