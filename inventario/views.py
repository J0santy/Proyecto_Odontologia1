from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
# IMPORTANTE: Asegúrate de importar los nuevos modelos que creamos
from .models import Producto, Pedido, DetallePedido

def get_carrito_context(request):
    carrito = request.session.get('carrito', {})
    if isinstance(carrito, list):
        carrito = {}
        request.session['carrito'] = carrito
        
    productos_en_carrito = []
    total_general = 0
    
    for p_id, cantidad in carrito.items():
        producto = Producto.objects.filter(id=p_id).first()
        if producto:
            subtotal = producto.precio * cantidad
            total_general += subtotal
            productos_en_carrito.append({
                'producto': producto,
                'cantidad': cantidad,
                'subtotal': subtotal
            })
            
    return {'productos_carrito': productos_en_carrito, 'total_carrito': total_general}

def lista_productos(request):
    busqueda = request.GET.get('q', '')
    productos = Producto.objects.filter(nombre__icontains=busqueda) if busqueda else Producto.objects.all()
    context = {'productos': productos, 'busqueda': busqueda}
    context.update(get_carrito_context(request))
    return render(request, 'inventario/lista_productos.html', context)

def detalle_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    context = {'producto': producto}
    context.update(get_carrito_context(request))
    return render(request, 'inventario/detalle_producto.html', context)

def agregar_al_carrito(request, producto_id):
    carrito = request.session.get('carrito', {})
    p_id = str(producto_id)
    carrito[p_id] = carrito.get(p_id, 0) + 1
    request.session['carrito'] = carrito
    request.session.modified = True
    messages.success(request, "Producto agregado.")
    return redirect(request.META.get('HTTP_REFERER', 'lista_productos'))

def modificar_carrito(request, producto_id, accion):
    carrito = request.session.get('carrito', {})
    p_id = str(producto_id)
    if p_id in carrito:
        if accion == 'aumentar':
            carrito[p_id] += 1
        elif accion == 'disminuir':
            carrito[p_id] -= 1
            if carrito[p_id] <= 0:
                del carrito[p_id]
    request.session['carrito'] = carrito
    request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER', 'lista_productos'))

def limpiar_carrito(request):
    request.session['carrito'] = {}
    request.session.modified = True
    messages.info(request, "Carrito vaciado.")
    return redirect(request.META.get('HTTP_REFERER', 'lista_productos'))

def finalizar_compra(request):
    carrito = request.session.get('carrito', {})
    if not carrito:
        messages.error(request, "El carrito está vacío.")
        return redirect('lista_productos')

    # 1. Calcular total y preparar lista de productos
    total_general = 0
    items_a_procesar = []
    
    for p_id, cantidad in carrito.items():
        producto = Producto.objects.get(id=p_id)
        total_general += (producto.precio * cantidad)
        items_a_procesar.append((producto, cantidad))

    # 2. Crear el registro del Pedido
    pedido = Pedido.objects.create(total=total_general)

    # 3. Crear los detalles y descontar stock
    for producto, cantidad in items_a_procesar:
        DetallePedido.objects.create(
            pedido=pedido,
            producto=producto,
            cantidad=cantidad,
            precio_unitario=producto.precio
        )
        # Descontamos el stock
        producto.stock -= cantidad
        producto.save()

    # 4. Limpiar sesión
    request.session['carrito'] = {}
    request.session.modified = True
    
    # Renderizamos la factura
    return render(request, 'inventario/factura.html', {'pedido': pedido})