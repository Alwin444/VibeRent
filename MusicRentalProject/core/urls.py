from django.contrib import admin
from django.urls import path
from rentals import views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('post/', views.upload_instrument, name='post_instrument'),
    path('toggle-availability/<int:item_id>/', views.toggle_availability, name='toggle_availability'),
    
    # Rental Paths
    path('rent/<int:item_id>/', views.rent_item, name='rent_item'),
    path('handle-request/<int:rental_id>/<str:action>/', views.handle_rent_request, name='handle_rent_request'),
    
    # NEW: Purchase Paths
    path('buy/<int:item_id>/', views.buy_item, name='buy_item'),
    path('handle-purchase/<int:purchase_id>/<str:action>/', views.handle_purchase_request, name='handle_purchase_request'),
    
    path('handle-seller/<int:profile_id>/<str:action>/', views.handle_seller_request, name='handle_seller_request'),
    path('delete-instrument/<int:item_id>/', views.delete_instrument, name='delete_instrument'),
    
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
]