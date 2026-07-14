from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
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
            productos_en_carrito.append({'producto': producto, 'cantidad': cantidad, 'subtotal': subtotal})
    return {'productos_carrito': productos_en_carrito, 'total_carrito': total_general}

@login_required(login_url='login')
def lista_productos(request):
    busqueda = request.GET.get('q', '')
    productos = Producto.objects.filter(nombre__icontains=busqueda) if busqueda else Producto.objects.all()
    context = {'productos': productos, 'busqueda': busqueda}
    context.update(get_carrito_context(request))
    return render(request, 'inventario/lista_productos.html', context)

@login_required(login_url='login')
def detalle_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    context = {'producto': producto}
    context.update(get_carrito_context(request))
    return render(request, 'inventario/detalle_producto.html', context)

@login_required(login_url='login')
def agregar_al_carrito(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    if producto.stock > 0:
        carrito = request.session.get('carrito', {})
        p_id = str(producto_id)
        carrito[p_id] = carrito.get(p_id, 0) + 1
        producto.stock -= 1
        producto.save()
        request.session['carrito'] = carrito
        request.session.modified = True
        messages.success(request, "Agregado.")
    return redirect(request.META.get('HTTP_REFERER', 'lista_productos'))

@login_required(login_url='login')
def modificar_carrito(request, producto_id, accion):
    producto = get_object_or_404(Producto, id=producto_id)
    carrito = request.session.get('carrito', {})
    p_id = str(producto_id)
    if p_id in carrito:
        if accion == 'aumentar' and producto.stock > 0:
            carrito[p_id] += 1
            producto.stock -= 1
            producto.save()
        elif accion == 'disminuir':
            carrito[p_id] -= 1
            producto.stock += 1
            producto.save()
            if carrito[p_id] <= 0:
                del carrito[p_id]
    request.session['carrito'] = carrito
    request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER', 'lista_productos'))

@login_required(login_url='login')
def limpiar_carrito(request):
    carrito = request.session.get('carrito', {})
    for p_id, cantidad in carrito.items():
        producto = Producto.objects.get(id=p_id)
        producto.stock += cantidad
        producto.save()
    request.session['carrito'] = {}
    request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER', 'lista_productos'))

@login_required(login_url='login')
def finalizar_compra(request):
    carrito = request.session.get('carrito', {})
    if not carrito: return redirect('lista_productos')
    total_general = 0
    items = []
    for p_id, cantidad in carrito.items():
        producto = Producto.objects.get(id=p_id)
        total_general += (producto.precio * cantidad)
        items.append((producto, cantidad))
    pedido = Pedido.objects.create(total=total_general, usuario=request.user)
    for producto, cantidad in items:
        DetallePedido.objects.create(pedido=pedido, producto=producto, cantidad=cantidad, precio_unitario=producto.precio)
    request.session['carrito'] = {}
    request.session.modified = True
    return render(request, 'inventario/factura.html', {'pedido': pedido})

@login_required(login_url='login')
def cerrar_sesion(request):
    logout(request)
    return redirect('login')

def registro(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else: form = UserCreationForm()
    return render(request, 'inventario/registro.html', {'form': form})