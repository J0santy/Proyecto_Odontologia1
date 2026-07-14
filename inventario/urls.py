from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.lista_productos, name='lista_productos'),
    path('producto/<int:producto_id>/', views.detalle_producto, name='detalle_producto'),
    path('agregar/<int:producto_id>/', views.agregar_al_carrito, name='agregar_al_carrito'),
    path('limpiar/', views.limpiar_carrito, name='limpiar_carrito'),
    path('modificar/<int:producto_id>/<str:accion>/', views.modificar_carrito, name='modificar_carrito'),
    path('finalizar/', views.finalizar_compra, name='finalizar_compra'),
    path('login/', auth_views.LoginView.as_view(template_name='inventario/login.html'), name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('registro/', views.registro, name='registro'),
]