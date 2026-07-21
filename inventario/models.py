from django.db import models
from django.contrib.auth.models import User

class Categoria(models.Model):
    nombre = models.CharField(max_length=50)
    
    def __str__(self): 
        return self.nombre

class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    descripcion = models.TextField(blank=True, null=True)
    
    # MODIFICACIÓN CLAVE: Usamos CharField en lugar de ImageField estricto. 
    # Esto te permite subir imágenes locales o pegar directamente URLs de Cloudinary/internet 
    # sin que Render vuelva a romper las fotos al reiniciar el servidor.
    imagen = models.CharField(max_length=500, blank=True, null=True)
    
    # Vinculación dinámica con categorías
    categoria = models.ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, blank=True)
    
    def __str__(self): 
        return self.nombre

class Pedido(models.Model):
    ESTADO_CHOICES = [('pendiente', 'Pendiente'), ('pagado', 'Pagado'), ('enviado', 'Enviado'), ('entregado', 'Entregado')]
    ENTREGA_CHOICES = [('domicilio', 'A Domicilio'), ('tienda', 'Retiro en Tienda')]
    PAGO_CHOICES = [('efectivo', 'Efectivo'), ('transferencia', 'Transferencia'), ('tarjeta', 'Tarjeta')]

    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    fecha = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    tipo_entrega = models.CharField(max_length=20, choices=ENTREGA_CHOICES, default='tienda')
    direccion_entrega = models.TextField(blank=True, null=True)
    metodo_pago = models.CharField(max_length=20, choices=PAGO_CHOICES, default='efectivo')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')

    def __str__(self): 
        return f"Pedido #{self.id} - {self.usuario.username} - {self.estado}"

class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, related_name='items', on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre} (Pedido #{self.pedido.id})"

# --- PERFIL DE USUARIO PARA FACTURACIÓN (CÉDULA) ---
class Perfil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    cedula = models.CharField(max_length=13, unique=True, null=True, blank=True) # Soporta cédula o RUC

    def __str__(self):
        return f"{self.user.username} - Cédula: {self.cedula}"