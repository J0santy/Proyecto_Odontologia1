from django.contrib import admin
from .models import Categoria, Producto, Pedido, DetallePedido

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    # Esto define qué columnas ves en la lista principal
    list_display = ('nombre', 'precio', 'stock', 'categoria')
    # Esto define el formulario de edición al entrar a un producto
    fields = ('nombre', 'precio', 'stock', 'categoria', 'descripcion', 'imagen')

# Registramos los otros modelos normalmente
admin.site.register(Categoria)
admin.site.register(Pedido)
admin.site.register(DetallePedido)