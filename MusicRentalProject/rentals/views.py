from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_not_required, login_required
from django.contrib import messages
from .forms import CustomUserCreationForm, InstrumentForm
from .models import Instrument, Rental

# 1. HOME VIEW (Public)
@login_not_required
def home(request):
    instruments = Instrument.objects.filter(is_available=True).order_by('-created_at')
    # Fixed: added 'rentals/' prefix
    return render(request, 'rentals/home.html', {'instruments': instruments})

# 2. REGISTER VIEW (Public)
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
    
    # Fixed: added 'rentals/' prefix
    return render(request, "rentals/register.html", {"register_form": form})

# 3. LOGIN VIEW (Public)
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
    
    # Fixed: added 'rentals/' prefix
    return render(request, "rentals/login.html", {"login_form": form})

# 4. LOGOUT VIEW
def logout_view(request):
    logout(request)
    messages.info(request, "You have successfully logged out.")
    return redirect("home")

# 5. DASHBOARD VIEW (Handles both Sellers and Users)
@login_required
def dashboard(request):
    profile = request.user.userprofile
    if profile.is_seller:
        instruments = request.user.instruments.all().order_by('-created_at')
        rent_requests = Rental.objects.filter(instrument__seller=request.user).order_by('-rented_on')
        # Fixed: added 'rentals/' prefix
        return render(request, 'rentals/seller_dashboard.html', {
            'instruments': instruments,
            'rent_requests': rent_requests,
            'profile': profile
        })
    else:
        my_rentals = request.user.rentals.all().order_by('-rented_on')
        # Fixed: added 'rentals/' prefix
        return render(request, 'rentals/user_dashboard.html', {'my_rentals': my_rentals})

# 6. UPLOAD INSTRUMENT (Seller Only)
@login_required
def upload_instrument(request):
    profile = request.user.userprofile
    if not profile.is_seller:
        messages.error(request, "Only sellers can upload instruments.")
        return redirect('dashboard')
    
    if not profile.is_approved_seller:
        messages.warning(request, "Your seller account is pending admin approval. You cannot upload yet.")
        return redirect('dashboard')

    if request.method == 'POST':
        form = InstrumentForm(request.POST)
        if form.is_valid():
            instrument = form.save(commit=False)
            instrument.seller = request.user
            instrument.save()
            messages.success(request, "Instrument uploaded successfully!")
            return redirect('dashboard')
    else:
        form = InstrumentForm()
    # Fixed: added 'rentals/' prefix
    return render(request, 'rentals/upload_instrument.html', {'form': form})

# 7. TOGGLE AVAILABILITY (Seller Only)
@login_required
def toggle_availability(request, item_id):
    instrument = get_object_or_404(Instrument, id=item_id, seller=request.user)
    instrument.is_available = not instrument.is_available
    instrument.save()
    status = "Available" if instrument.is_available else "Out of Stock"
    messages.success(request, f"Updated: {instrument.title} is now {status}.")
    return redirect('dashboard')

# 8. RENT ITEM VIEW (User Submits Request)
@login_required
def rent_item(request, item_id):
    instrument = get_object_or_404(Instrument, id=item_id, is_available=True)
    if request.method == 'POST':
        if instrument.seller == request.user:
            messages.error(request, "You cannot rent your own instrument.")
            return redirect('home')

        Rental.objects.create(
            instrument=instrument,
            renter=request.user,
            status='Pending'
        )
        messages.success(request, f"Rental request for {instrument.title} sent to the seller!")
        return redirect('dashboard')
        
    # Fixed: added 'rentals/' prefix
    return render(request, 'rentals/rent.html', {'item': instrument})

# 9. HANDLE RENT REQUEST (Seller Accepts/Rejects/Completes)
@login_required
def handle_rent_request(request, rental_id, action):
    rental = get_object_or_404(Rental, id=rental_id, instrument__seller=request.user)
    
    if action == 'approve':
        rental.status = 'Approved'
        rental.instrument.is_available = False # Take out of stock while rented
        rental.instrument.save()
        messages.success(request, f"Approved rental for {rental.instrument.title}.")
    elif action == 'reject':
        rental.status = 'Rejected'
        messages.info(request, f"Rejected rental request for {rental.instrument.title}.")
    elif action == 'complete':
        rental.status = 'Completed'
        rental.instrument.is_available = True # Bring back to stock
        rental.instrument.save()
        messages.success(request, f"Marked {rental.instrument.title} as completed and returned to stock.")
        
    rental.save()
    return redirect('dashboard')