from django.db import models
from django.contrib.auth.models import User  # Necesario para vincular el pedido al usuario
from django.core.exceptions import ValidationError

class Categoria(models.Model):
    nombre = models.CharField(max_length=50)

    def __str__(self):
        return self.nombre

class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, null=True)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)

    def clean(self):
        if self.stock < 0:
            raise ValidationError({'stock': "El stock no puede ser negativo."})
        if self.precio <= 0:
            raise ValidationError({'precio': "El precio debe ser mayor a cero."})

    def __str__(self):
        return self.nombre

# --- MODELOS ACTUALIZADOS ---

class Pedido(models.Model):
    # Relacionamos el pedido con el usuario que inició sesión
    usuario = models.ForeignKey(User, on_delete=models.CASCADE) 
    fecha = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"Pedido #{self.id} - {self.usuario.username} - ${self.total}"

class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, related_name='items', on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre}"