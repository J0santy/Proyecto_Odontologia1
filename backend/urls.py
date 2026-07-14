from django.contrib import admin
from django.urls import path, include 
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Panel de control del administrador (solo para ti)
    path('admin/', admin.site.urls),
    
    # La tienda vive en la raíz ''
    # Con esto, al entrar a 127.0.0.1:8000/ verás tu catálogo directamente
    path('', include('inventario.urls')), 
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)