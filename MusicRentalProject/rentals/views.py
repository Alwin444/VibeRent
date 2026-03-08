from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_not_required, login_required
from django.contrib import messages
from .forms import CustomUserCreationForm, InstrumentForm
from .models import Instrument, Rental, Purchase, UserProfile

@login_not_required
def home(request):
    if request.user.is_authenticated and not request.user.is_superuser:
        if hasattr(request.user, 'userprofile') and request.user.userprofile.is_seller:
            messages.info(request, "Sellers can only manage listings from their dashboard.")
            return redirect('dashboard')
            
    instruments = Instrument.objects.filter(is_available=True).order_by('-created_at')
    return render(request, 'rentals/home.html', {'instruments': instruments})

@login_not_required
def register_view(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            if user.userprofile.is_seller:
                messages.success(request, "Registered as a seller! Please wait for Admin approval to upload items.")
            else:
                messages.success(request, "Registration successful! Welcome to MusicRent.")
            return redirect("dashboard")
        else:
            messages.error(request, "Unsuccessful registration. Please correct the errors below.")
    else:
        form = CustomUserCreationForm()
    return render(request, "rentals/register.html", {"register_form": form})

@login_not_required
def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.info(request, f"Welcome back, {username}!")
                return redirect("dashboard")
        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, "rentals/login.html", {"login_form": form})

def logout_view(request):
    logout(request)
    messages.info(request, "You have successfully logged out.")
    return redirect("home")

@login_required
def dashboard(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.user.is_superuser:
        pending_sellers = UserProfile.objects.filter(is_seller=True, is_approved_seller=False)
        approved_sellers = UserProfile.objects.filter(is_seller=True, is_approved_seller=True)
        all_rentals = Rental.objects.all().order_by('-rented_on')
        return render(request, 'rentals/admin_dashboard.html', {
            'pending_sellers': pending_sellers,
            'approved_sellers': approved_sellers,
            'all_rentals': all_rentals
        })
    
    elif profile.is_seller and profile.is_approved_seller:
        instruments = request.user.instruments.all().order_by('-created_at')
        rent_requests = Rental.objects.filter(instrument__seller=request.user).order_by('-rented_on')
        purchase_requests = Purchase.objects.filter(instrument__seller=request.user).order_by('-purchased_on')
        return render(request, 'rentals/seller_dashboard.html', {
            'instruments': instruments,
            'rent_requests': rent_requests,
            'purchase_requests': purchase_requests,
            'profile': profile
        })
        
    else:
        my_rentals = request.user.rentals.all().order_by('-rented_on')
        my_purchases = request.user.purchases.all().order_by('-purchased_on')
        return render(request, 'rentals/user_dashboard.html', {'my_rentals': my_rentals, 'my_purchases': my_purchases, 'profile': profile})

@login_required
def handle_seller_request(request, profile_id, action):
    if not request.user.is_superuser:
        messages.error(request, "Access denied. Admins only.")
        return redirect('dashboard')
        
    profile = get_object_or_404(UserProfile, id=profile_id)
    if action == 'approve':
        profile.is_approved_seller = True
        profile.save()
        messages.success(request, f"Approved {profile.user.username} as a seller!")
    elif action == 'decline' or action == 'dismiss':
        profile.is_approved_seller = False
        profile.is_seller = False
        profile.save()
        messages.info(request, f"Removed seller privileges for {profile.user.username}.")
    return redirect('dashboard')

@login_required
def upload_instrument(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if not profile.is_seller or not profile.is_approved_seller:
        messages.error(request, "Only approved sellers can upload instruments.")
        return redirect('dashboard')

    if request.method == 'POST':
        form = InstrumentForm(request.POST)
        if form.is_valid():
            instrument = form.save(commit=False)
            instrument.seller = request.user
            instrument.save()
            messages.success(request, "Instrument listed successfully!")
            return redirect('dashboard')
    else:
        form = InstrumentForm()
    return render(request, 'rentals/upload_instrument.html', {'form': form})

@login_required
def toggle_availability(request, item_id):
    instrument = get_object_or_404(Instrument, id=item_id, seller=request.user)
    instrument.is_available = not instrument.is_available
    instrument.save()
    status = "Available" if instrument.is_available else "Out of Stock"
    messages.success(request, f"Updated: {instrument.title} is now {status}.")
    return redirect('dashboard')

# ====== RENTAL WORKFLOW ======
@login_required
def rent_item(request, item_id):
    instrument = get_object_or_404(Instrument, id=item_id, is_available=True, is_for_rent=True)
    if request.method == 'POST':
        if instrument.seller == request.user:
            messages.error(request, "You cannot rent your own instrument.")
            return redirect('home')
        
        days = request.POST.get('days', 1)
        Rental.objects.create(instrument=instrument, renter=request.user, status='Pending', days=days)
        messages.success(request, f"Rental request for {instrument.title} sent to the seller!")
        return redirect('dashboard')
    return render(request, 'rentals/rent.html', {'item': instrument})

@login_required
def handle_rent_request(request, rental_id, action):
    rental = get_object_or_404(Rental, id=rental_id, instrument__seller=request.user)
    if action == 'approve':
        rental.status = 'Approved'
        rental.instrument.is_available = False 
        rental.instrument.save()
        messages.success(request, f"Approved rental for {rental.instrument.title}.")
    elif action == 'reject':
        rental.status = 'Rejected'
        messages.info(request, f"Rejected rental request for {rental.instrument.title}.")
    elif action == 'complete':
        rental.status = 'Completed'
        rental.instrument.is_available = True 
        rental.instrument.save()
        messages.success(request, f"Returned {rental.instrument.title} back to stock.")
    rental.save()
    return redirect('dashboard')


# ====== PURCHASE WORKFLOW ======
@login_required
def buy_item(request, item_id):
    instrument = get_object_or_404(Instrument, id=item_id, is_available=True, is_for_sale=True)
    if request.method == 'POST':
        if instrument.seller == request.user:
            messages.error(request, "You cannot buy your own instrument.")
            return redirect('home')
        
        address = request.POST.get('address')
        contact = request.POST.get('contact')
        payment_method = request.POST.get('payment_method', 'Credit Card')

        if address and contact:
            Purchase.objects.create(
                instrument=instrument,
                buyer=request.user,
                address=address,
                contact_number=contact,
                payment_method=payment_method,
                status='Pending'
            )
            messages.success(request, f"Purchase order for {instrument.title} placed successfully!")
            return redirect('dashboard')
        else:
            messages.error(request, "Please provide address and contact details.")
            
    return render(request, 'rentals/buy.html', {'item': instrument})

@login_required
def handle_purchase_request(request, purchase_id, action):
    purchase = get_object_or_404(Purchase, id=purchase_id, instrument__seller=request.user)
    if action == 'approve':
        purchase.status = 'Approved'
        purchase.instrument.is_available = False # Item is sold
        purchase.instrument.save()
        messages.success(request, f"Purchase Approved (Shipped) for {purchase.instrument.title}.")
    elif action == 'reject':
        purchase.status = 'Rejected'
        messages.info(request, f"Rejected purchase order for {purchase.instrument.title}.")
    elif action == 'complete':
        purchase.status = 'Completed'
        messages.success(request, f"Purchase marked as Delivered for {purchase.instrument.title}.")
    purchase.save()
    return redirect('dashboard')


@login_required
def delete_instrument(request, item_id):
    instrument = get_object_or_404(Instrument, id=item_id)
    
    # Check if the user is an admin OR the seller who owns the instrument
    if not (request.user.is_superuser or request.user == instrument.seller):
        messages.error(request, "Access denied. You can only remove your own items.")
        return redirect('dashboard')
        
    if request.method == 'POST':
        title = instrument.title
        instrument.delete()
        messages.success(request, f"Instrument '{title}' removed.")
        
    # Redirect back to the page the user came from (either seller dashboard or home)
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('home')