from django.contrib import admin
from .models import (Category, UserProfile, Resource, ResourceImage, Booking,
                     LocationSession, LocationUpdate, Transaction, Review,
                     Notification, Dispute, SavedResource)

class ResourceImageInline(admin.TabularInline):
    model = ResourceImage
    extra = 0

@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "category", "condition", "is_free", "available", "created_at")
    list_filter = ("available", "category", "condition", "is_free", "created_at")
    search_fields = ("title", "description", "owner__username", "pickup_address")
    list_editable = ("available",)
    readonly_fields = ("created_at", "updated_at")
    inlines = (ResourceImageInline,)
    ordering = ("-created_at",)

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "resource", "borrower", "owner", "status", "start_date", "end_date", "created_at")
    list_filter = ("status", "start_date", "created_at")
    search_fields = ("resource__title", "borrower__username", "owner__username")
    readonly_fields = ("pickup_otp", "return_otp", "created_at", "updated_at")

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon")
    search_fields = ("name",)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "community", "is_verified", "created_at")
    list_filter = ("is_verified", "created_at")
    search_fields = ("user__username", "user__email", "community")

admin.site.register([LocationSession, LocationUpdate, Transaction, Review,
                     Notification, Dispute, SavedResource])
admin.site.site_header = "ShareLoop Administration"
admin.site.site_title = "ShareLoop Admin"
admin.site.index_title = "Marketplace management"
