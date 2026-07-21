from .models import Producto

def carrito_processor(request):
    # Primero verificamos si el usuario está autenticado
    # Si no lo está, devolvemos valores vacíos inmediatamente
    if not request.user.is_authenticated:
        return {'productos_carrito': [], 'total_carrito': 0, 'total_items': 0}

    carrito = request.session.get('carrito', {})
    
    # Aseguramos que carrito sea un diccionario (por si la sesión quedó corrupta)
    if not isinstance(carrito, dict): 
        carrito = {}
    
    productos, total, items = [], 0, 0
    
    for p_id, cant in carrito.items():
        # Usamos .filter() y .first() es correcto, pero aseguramos el cast a entero del ID
        try:
            p = Producto.objects.filter(id=int(p_id)).first()
            if p:
                productos.append({'producto': p, 'cantidad': cant})
                total += (p.precio * cant)
                items += cant
        except (ValueError, TypeError):
            continue # Si el ID no es un número válido, saltamos ese item
            
    return {'productos_carrito': productos, 'total_carrito': total, 'total_items': items}