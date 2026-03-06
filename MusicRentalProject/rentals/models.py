from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

# 1. User Profile (Distinguishes regular users from sellers and handles approvals)
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_seller = models.BooleanField(default=False)
    is_approved_seller = models.BooleanField(default=False)

    def __str__(self):
        role = 'Seller' if self.is_seller else 'User'
        status = '(Approved)' if self.is_approved_seller else '(Pending Approval)' if self.is_seller else ''
        return f"{self.user.username} - {role} {status}"

# 2. Instrument Model (Items available for rent)
class Instrument(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    image_url = models.URLField(max_length=500, blank=True, null=True, default="https://images.unsplash.com/photo-1550291652-6ea9114a47b1?w=500")
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='instruments')
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} (${self.price_per_day}/day)"

# 3. Rental Model (Tracks who rented what and order status)
class Rental(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Completed', 'Completed')
    ]
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE)
    renter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rentals')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    rented_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.renter.username} requested {self.instrument.title} - {self.status}"

# Auto-create a UserProfile when a User is created
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)