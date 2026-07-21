from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('registro/', views.registro, name='registro'),
    path('', views.lista_productos, name='lista_productos'),
    path('producto/<int:producto_id>/', views.detalle_producto, name='detalle_producto'),
    path('agregar/<int:producto_id>/', views.agregar_al_carrito, name='agregar_al_carrito'),
    path('modificar/<int:producto_id>/<str:accion>/', views.modificar_carrito, name='modificar_carrito'),
    path('eliminar/<int:producto_id>/', views.eliminar_del_carrito, name='eliminar_del_carrito'),
    path('limpiar/', views.limpiar_carrito, name='limpiar_carrito'),
    
    # RUTA MODIFICADA AQUÍ:
    path('finalizar/', views.procesar_checkout, name='finalizar_compra'),
    
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('exportar-csv/', views.exportar_csv, name='exportar_csv'),
    path('historial/', views.historial_pedidos, name='historial_pedidos'),
    path('repetir-pedido/<int:pedido_id>/', views.repetir_pedido, name='repetir_pedido'),

    # NUEVAS RUTAS PARA LA GESTIÓN DE INVENTARIO DEL CLIENTE (PANEL ANTI-TOTOS)
    path('admin-dashboard/inventario/', views.gestionar_inventario_view, name='gestionar_inventario'),
    path('admin-dashboard/producto/nuevo/', views.crear_producto_admin, name='crear_producto_admin'),
    path('admin-dashboard/producto/editar/<int:producto_id>/', views.editar_producto_admin, name='editar_producto_admin'),
    path('admin-dashboard/categoria/nueva/', views.crear_categoria_admin, name='crear_categoria_admin'),
    path('admin-dashboard/producto/eliminar/<int:producto_id>/', views.eliminar_producto_admin, name='eliminar_producto_admin'),
    path('admin-dashboard/pedido/estado/<int:pedido_id>/', views.cambiar_estado_pedido, name='cambiar_estado_pedido'),
    path('pedido/detalle/<int:pedido_id>/', views.detalle_pedido_cliente, name='detalle_pedido_cliente'),
    path('admin-dashboard/categoria/editar/<int:categoria_id>/', views.editar_categoria_admin, name='editar_categoria_admin'),
]