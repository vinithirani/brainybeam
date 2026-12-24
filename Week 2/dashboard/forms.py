from django import forms
from django.contrib.auth.models import User

from content.models import Service
from orders.models import Booking
from payments.models import Payment
from contact.models import ContactEnquiry


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ('name', 'description', 'price', 'image', 'is_available')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Home Cleaning'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe what is included in this service...'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise forms.ValidationError('Price must be greater than zero.')
        return price

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and hasattr(image, 'content_type'):
            allowed = ('image/jpeg', 'image/png', 'image/webp', 'image/gif')
            if image.content_type not in allowed:
                raise forms.ValidationError('Please upload a valid image file (JPEG, PNG, WebP, or GIF).')
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError('Image file size must be 5 MB or less.')
        return image


class CustomerEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }


class BookingStatusForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ('status',)
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
        }


class PaymentStatusForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ('status', 'notes')
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UTR / receipt verification note'}),
        }

    def clean(self):
        cleaned = super().clean()
        new_status = cleaned.get('status')
        notes = (cleaned.get('notes') or '').strip()
        if not new_status:
            return cleaned
        if not self.instance.can_transition_to(new_status):
            raise forms.ValidationError(
                f'Invalid status transition from {self.instance.status} to {new_status}.'
            )
        if new_status == 'Paid' and self.instance.status != 'Paid' and not notes:
            raise forms.ValidationError(
                'Please enter a verification note (e.g., UTR reference or "Cash received by technician") before marking Paid.'
            )
        return cleaned


class EnquiryStatusForm(forms.ModelForm):
    class Meta:
        model = ContactEnquiry
        fields = ('status',)
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
        }
