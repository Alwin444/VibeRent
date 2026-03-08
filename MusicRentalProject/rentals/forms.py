from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Instrument

class CustomUserCreationForm(UserCreationForm):
    is_seller = forms.BooleanField(
        required=False, 
        label="Register as a Seller (Requires Admin Approval)",
        widget=forms.CheckboxInput(attrs={'class': 'w-5 h-5 text-indigo-600 rounded mr-2'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field != 'is_seller':
                self.fields[field].widget.attrs.update({
                    'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4'
                })

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            user.userprofile.is_seller = self.cleaned_data.get('is_seller', False)
            user.userprofile.save()
        return user

class InstrumentForm(forms.ModelForm):
    class Meta:
        model = Instrument
        fields = ['title', 'description', 'image_url', 'is_for_rent', 'price_per_day', 'is_for_sale', 'sale_price']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4'}),
            'description': forms.Textarea(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4', 'rows': 4}),
            'image_url': forms.URLInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4', 'placeholder': 'Optional Image URL'}),
            
            # Rent configuration
            'is_for_rent': forms.CheckboxInput(attrs={'class': 'w-5 h-5 text-indigo-600 rounded mr-2 align-middle', 'id': 'id_is_for_rent'}),
            'price_per_day': forms.NumberInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4', 'placeholder': 'Price per day (if renting)', 'step': '0.01', 'id': 'id_price_per_day'}),
            
            # Sale configuration
            'is_for_sale': forms.CheckboxInput(attrs={'class': 'w-5 h-5 text-green-600 rounded mr-2 align-middle', 'id': 'id_is_for_sale'}),
            'sale_price': forms.NumberInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4', 'placeholder': 'Total sale price (if selling)', 'step': '0.01', 'id': 'id_sale_price'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        is_for_rent = cleaned_data.get('is_for_rent')
        price_per_day = cleaned_data.get('price_per_day')
        is_for_sale = cleaned_data.get('is_for_sale')
        sale_price = cleaned_data.get('sale_price')

        # Rule 1: Must select at least one listing type
        if not is_for_rent and not is_for_sale:
            raise forms.ValidationError("You must list the instrument for at least Rent or Sale.")
        
        # Rule 2: If Rent is checked, price_per_day cannot be empty
        if is_for_rent and price_per_day is None:
            self.add_error('price_per_day', "Please provide a price per day for renting.")
            
        # Rule 3: If Sale is checked, sale_price cannot be empty
        if is_for_sale and sale_price is None:
            self.add_error('sale_price', "Please provide a total sale price.")
            
        # Clean up unselected fields
        if not is_for_rent:
            cleaned_data['price_per_day'] = None
        if not is_for_sale:
            cleaned_data['sale_price'] = None

        return cleaned_data