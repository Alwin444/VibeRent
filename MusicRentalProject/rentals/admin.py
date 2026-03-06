from django.contrib import admin
from .models import UserProfile, Instrument, Rental

# Register your models here so the Admin can manage them in /admin/

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'is_seller', 'is_approved_seller']
    list_filter = ['is_seller', 'is_approved_seller']
    list_editable = ['is_approved_seller']
    search_fields = ['user__username', 'user__email']
    actions = ['approve_sellers', 'discard_sellers']

    def approve_sellers(self, request, queryset):
        queryset.update(is_approved_seller=True)
    approve_sellers.short_description = "Approve selected sellers"

    def discard_sellers(self, request, queryset):
        queryset.update(is_approved_seller=False)
    discard_sellers.short_description = "Discard selected sellers (Revoke approval)"

@admin.register(Instrument)
class InstrumentAdmin(admin.ModelAdmin):
    list_display = ['title', 'seller', 'price_per_day', 'is_available', 'created_at']
    list_filter = ['is_available']
    search_fields = ['title']

@admin.register(Rental)
class RentalAdmin(admin.ModelAdmin):
    list_display = ['instrument', 'renter', 'status', 'rented_on']
    list_filter = ['status']
    list_editable = ['status']