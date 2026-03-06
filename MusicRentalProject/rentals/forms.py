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
            # UserProfile is auto-created, we just need to update it
            user.userprofile.is_seller = self.cleaned_data.get('is_seller', False)
            user.userprofile.save()
        return user

class InstrumentForm(forms.ModelForm):
    class Meta:
        model = Instrument
        fields = ['title', 'description', 'price_per_day', 'image_url']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4'}),
            'description': forms.Textarea(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4', 'rows': 4}),
            'price_per_day': forms.NumberInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4'}),
            'image_url': forms.URLInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded mt-1 mb-4', 'placeholder': 'Optional Image URL'}),
        }