from django.contrib import admin
from django.urls import path
from rentals import views

urlpatterns = [
    # Admin Panel Route
    path('admin/', admin.site.urls),
    
    # Core Application Routes
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('post/', views.upload_instrument, name='post_instrument'),
    path('toggle-availability/<int:item_id>/', views.toggle_availability, name='toggle_availability'),
    path('rent/<int:item_id>/', views.rent_item, name='rent_item'),
    path('handle-request/<int:rental_id>/<str:action>/', views.handle_rent_request, name='handle_rent_request'),
    
    # Authentication Routes
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
]