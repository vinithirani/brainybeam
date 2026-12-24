from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import ContactEnquiryForm


def contact_view(request):
    initial = {}
    if request.user.is_authenticated:
        full_name = f'{request.user.first_name} {request.user.last_name}'.strip()
        initial['name'] = full_name or request.user.username
        initial['email'] = request.user.email
        profile = getattr(request.user, 'profile', None)
        if profile and profile.phone:
            initial['phone'] = profile.phone

    if request.method == 'POST':
        form = ContactEnquiryForm(request.POST)
        if form.is_valid():
            # Silently ignore spam submissions that fill the hidden honeypot field
            if form.cleaned_data.get('website'):
                messages.success(request, 'Thank you! Your message has been received.')
                return redirect('contact')

            enquiry = form.save(commit=False)
            if request.user.is_authenticated:
                enquiry.customer = request.user
            enquiry.save()
            messages.success(request, 'Thank you for contacting ServiceHub! We have saved your enquiry and will respond soon.')
            return redirect('contact')
        messages.error(request, 'Please correct the errors highlighted in the form below.')
    else:
        form = ContactEnquiryForm(initial=initial)

    return render(request, 'contact/contact.html', {'form': form})
