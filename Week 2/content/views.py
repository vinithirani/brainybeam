from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Service


def home(request):
    available_services = Service.objects.filter(is_available=True).order_by('id')
    context = {
        'popular_services': available_services[:6],
        'featured_services': available_services[:3],
        'total_services': available_services.count(),
    }
    return render(request, 'content/home.html', context)


def about(request):
    context = {
        'total_services': Service.objects.filter(is_available=True).count(),
    }
    return render(request, 'content/about.html', context)


def service_list(request):
    query = request.GET.get('q', '').strip()
    services = Service.objects.filter(is_available=True).order_by('name')
    if query:
        services = services.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    context = {
        'services': services,
        'query': query,
    }
    return render(request, 'content/service_list.html', context)


def service_detail(request, pk):
    service = get_object_or_404(Service, pk=pk)
    related_services = (
        Service.objects.filter(is_available=True)
        .exclude(pk=service.pk)
        .order_by('id')[:3]
    )
    context = {
        'service': service,
        'related_services': related_services,
    }
    return render(request, 'content/service_detail.html', context)


def pricing(request):
    services = Service.objects.filter(is_available=True).order_by('price', 'name')
    context = {
        'services': services,
    }
    return render(request, 'content/pricing.html', context)
