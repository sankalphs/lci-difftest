from django.http import JsonResponse
from django.shortcuts import render

from .models import Item


def index(request):
    return render(request, "items/Index.html", {"items": Item.objects.order_by("name")})  # planted bug: letter case


def health(request):
    return JsonResponse({"ok": True, "n": Item.objects.count()})
