from django.conf import settings
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
import secrets

class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    icon = models.CharField(max_length=20, blank=True, default="📦")
    def __str__(self): return self.name

class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=20, blank=True)
    bio = models.TextField(blank=True)
    community = models.CharField(max_length=120, blank=True, help_text="College, workplace or community")
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.user.username

class Resource(models.Model):
    CONDITION = [("new", "New"), ("good", "Good"), ("fair", "Fair"), ("worn", "Worn")]
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resources")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="resources")
    title = models.CharField(max_length=150)
    description = models.TextField()
    image = models.ImageField(upload_to="resources/", blank=True, null=True)
    condition = models.CharField(max_length=12, choices=CONDITION, default="good")
    daily_rate = models.DecimalField(max_digits=9, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    deposit = models.DecimalField(max_digits=9, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    is_free = models.BooleanField(default=True)
    pickup_address = models.CharField(max_length=255)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    available = models.BooleanField(default=True)
    is_listed = models.BooleanField(default=True, help_text="Whether this resource appears in public Explore listings")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return self.title

class ResourceImage(models.Model):
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="resources/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

class Booking(models.Model):
    STATUS = [
        ("pending", "Pending"), ("accepted", "Accepted"), ("rejected", "Rejected"),
        ("cancelled", "Cancelled"), ("active", "Active"), ("completed", "Completed"),
    ]
    resource = models.ForeignKey(Resource, on_delete=models.PROTECT, related_name="bookings")
    borrower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="borrowings")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lending_bookings")
    start_date = models.DateField()
    end_date = models.DateField()
    message = models.TextField(blank=True)
    borrower_address = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="pending")
    continue_sharing = models.BooleanField(default=True, help_text="Republish this resource after it is returned")
    rental_total = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    deposit_amount = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    pickup_otp = models.CharField(max_length=6, blank=True)
    return_otp = models.CharField(max_length=6, blank=True)
    pickup_verified = models.BooleanField(default=False)
    return_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return f"{self.resource.title} #{self.pk}"

class LocationSession(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="location_session")
    shared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    active = models.BooleanField(default=True)
    started_at = models.DateTimeField(auto_now_add=True)
    stopped_at = models.DateTimeField(null=True, blank=True)

class LocationUpdate(models.Model):
    session = models.ForeignKey(LocationSession, on_delete=models.CASCADE, related_name="updates")
    latitude = models.FloatField()
    longitude = models.FloatField()
    accuracy = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["created_at"]

class Transaction(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="transaction")
    amount = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    commission = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    status = models.CharField(max_length=20, default="simulated")
    reference = models.CharField(max_length=40, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def save(self, *args, **kwargs):
        if not self.reference: self.reference = "SIM-" + secrets.token_hex(6).upper()
        super().save(*args, **kwargs)

class Review(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="given_reviews")
    reviewee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["booking", "reviewer"], name="unique_booking_reviewer")]

class Notification(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class Dispute(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="disputes")
    opened_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reason = models.TextField()
    status = models.CharField(max_length=20, default="open")
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class SavedResource(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "resource"], name="unique_saved_resource")]
