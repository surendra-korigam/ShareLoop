from django.contrib.auth.models import User
from django.db.models import Q
from rest_framework import serializers
from .models import (UserProfile, Category, Resource, Booking, Review, Notification,
                     Transaction, LocationUpdate, Dispute, SavedResource)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email"]

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ["phone", "bio", "community", "avatar", "is_verified"]

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    community = serializers.CharField(write_only=True, required=False, allow_blank=True)
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "password", "community"]
    def create(self, validated_data):
        community = validated_data.pop("community", "")
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.create(user=user, community=community)
        return user

class CategorySerializer(serializers.ModelSerializer):
    class Meta: model = Category; fields = "__all__"

class ResourceSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    image = serializers.ImageField(required=True, allow_null=False)
    pickup_address = serializers.CharField(write_only=True)
    owner_pickup_address = serializers.SerializerMethodField()
    class Meta:
        model = Resource
        fields = "__all__"
        read_only_fields = ["owner", "available", "is_listed", "created_at", "updated_at", "owner_pickup_address"]
    def get_owner_pickup_address(self, obj):
        request = self.context.get("request")
        return obj.pickup_address if request and request.user.is_authenticated and request.user.id == obj.owner_id else ""
    def validate(self, attrs):
        is_free = attrs.get("is_free", getattr(self.instance, "is_free", True))
        daily_rate = attrs.get("daily_rate", getattr(self.instance, "daily_rate", 0))
        deposit = attrs.get("deposit", getattr(self.instance, "deposit", 0))
        if daily_rate < 0 or deposit < 0:
            raise serializers.ValidationError("Prices cannot be negative.")
        if not is_free and daily_rate <= 0:
            raise serializers.ValidationError({"daily_rate": "Enter a daily price greater than ₹0, or choose free sharing."})
        if is_free:
            attrs["daily_rate"] = 0
        return attrs

class BookingSerializer(serializers.ModelSerializer):
    borrower = UserSerializer(read_only=True)
    owner = UserSerializer(read_only=True)
    resource_title = serializers.CharField(source="resource.title", read_only=True)
    resource_address = serializers.SerializerMethodField()
    owner_pickup_address = serializers.SerializerMethodField()
    borrower_address = serializers.SerializerMethodField()
    borrower_address_input = serializers.CharField(write_only=True, source="borrower_address", required=True, max_length=255)
    class Meta:
        model = Booking
        fields = "__all__"
        read_only_fields = ["borrower", "owner", "status", "rental_total", "deposit_amount",
                            "pickup_otp", "return_otp", "pickup_verified", "return_verified",
                            "created_at", "updated_at", "resource_address", "owner_pickup_address", "borrower_address"]
    def _addresses_visible(self, obj):
        return obj.status in ["accepted", "active", "completed"]
    def get_resource_address(self, obj):
        request = self.context.get("request")
        if request and request.user.id == obj.owner_id:
            return obj.resource.pickup_address
        return obj.resource.pickup_address if self._addresses_visible(obj) else ""
    def get_owner_pickup_address(self, obj):
        return obj.resource.pickup_address if self._addresses_visible(obj) else ""
    def get_borrower_address(self, obj):
        return obj.borrower_address if self._addresses_visible(obj) else ""
    def validate(self, attrs):
        request = self.context["request"]
        resource = attrs["resource"]
        if not attrs.get("borrower_address", "").strip():
            raise serializers.ValidationError({"borrower_address_input": "Please enter your pickup/delivery address."})
        if resource.owner_id == request.user.id:
            raise serializers.ValidationError("You cannot borrow your own resource.")
        if not resource.available:
            raise serializers.ValidationError({"resource": "This resource is currently unavailable, but its listing remains visible."})
        if attrs["end_date"] < attrs["start_date"]:
            raise serializers.ValidationError("End date must be on or after start date.")
        if attrs["start_date"].isoformat() < __import__("datetime").date.today().isoformat():
            raise serializers.ValidationError("Start date cannot be in the past.")
        conflict = Booking.objects.filter(resource=resource, status__in=["accepted", "active"]).filter(
            start_date__lte=attrs["end_date"], end_date__gte=attrs["start_date"])
        if conflict.exists():
            raise serializers.ValidationError("This resource is already booked for those dates.")
        return attrs

class ReviewSerializer(serializers.ModelSerializer):
    reviewer = UserSerializer(read_only=True)
    class Meta:
        model = Review
        fields = "__all__"
        read_only_fields = ["reviewer"]
    def validate(self, attrs):
        booking = attrs["booking"]
        user = self.context["request"].user
        if booking.status != "completed" or user.id not in [booking.borrower_id, booking.owner_id]:
            raise serializers.ValidationError("Only participants can review a completed booking.")
        attrs["reviewee"] = booking.owner if user == booking.borrower else booking.borrower
        return attrs

class NotificationSerializer(serializers.ModelSerializer):
    class Meta: model = Notification; fields = "__all__"

class TransactionSerializer(serializers.ModelSerializer):
    class Meta: model = Transaction; fields = "__all__"

class LocationUpdateSerializer(serializers.ModelSerializer):
    class Meta: model = LocationUpdate; fields = ["id", "latitude", "longitude", "accuracy", "created_at"]

class DisputeSerializer(serializers.ModelSerializer):
    class Meta: model = Dispute; fields = "__all__"; read_only_fields = ["opened_by", "status", "admin_note", "created_at"]

class SavedResourceSerializer(serializers.ModelSerializer):
    class Meta: model = SavedResource; fields = "__all__"
