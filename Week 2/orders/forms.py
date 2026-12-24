from datetime import date
from django import forms

from .models import Booking

BOOKING_PAYMENT_CHOICES = [
    ('UPI QR', 'UPI QR Code (GPay / PhonePe / Paytm / BHIM)'),
    ('Cash on Service', 'Cash on Service'),
]


class BookingForm(forms.ModelForm):
    payment_method = forms.ChoiceField(
        choices=BOOKING_PAYMENT_CHOICES,
        initial='UPI QR',
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='Choose UPI QR Code to scan & pay, or Cash on Service to pay after the job is done.',
    )

    class Meta:
        model = Booking
        fields = ('appointment_date', 'appointment_time', 'contact_number', 'address', 'instructions')
        widgets = {
            'appointment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'appointment_time': forms.Select(attrs={'class': 'form-select'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit mobile number'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'House/Flat no., street, landmark, city'}),
            'instructions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional notes for the technician (e.g., gate code, issue details)'}),
        }

    def __init__(self, *args, service=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.service = service
        self.fields['appointment_date'].widget.attrs['min'] = date.today().isoformat()

    def clean_appointment_date(self):
        appt_date = self.cleaned_data['appointment_date']
        if appt_date < date.today():
            raise forms.ValidationError('Appointment date cannot be in the past.')
        return appt_date

    def clean_contact_number(self):
        phone = self.cleaned_data['contact_number'].strip()
        digits = phone.replace('+', '').replace('-', '').replace(' ', '')
        if not digits.isdigit() or len(digits) < 10:
            raise forms.ValidationError('Please enter a valid contact number (at least 10 digits).')
        return phone

    def clean(self):
        cleaned_data = super().clean()
        appt_date = cleaned_data.get('appointment_date')
        appt_time = cleaned_data.get('appointment_time')
        if self.service and appt_date and appt_time:
            slot_taken = Booking.objects.filter(
                service=self.service,
                appointment_date=appt_date,
                appointment_time=appt_time,
            ).exclude(status='Cancelled').exists()
            if slot_taken:
                raise forms.ValidationError(
                    'That date and time slot is already booked for this service. Please choose another slot.'
                )
        return cleaned_data
