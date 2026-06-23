from django.contrib import admin
from .models import Categoria, Producto, Pedido, DetallePedido

# Registramos los modelos para que aparezcan en el panel
admin.site.register(Categoria)
admin.site.register(Producto)
admin.site.register(Pedido)
admin.site.register(DetallePedido)