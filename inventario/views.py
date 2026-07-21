import openpyxl
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import logout, login, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.forms import ModelForm
from django.core.exceptions import ValidationError
from .models import Producto, Pedido, DetallePedido, Categoria, Perfil

# --- CONTEXTO GLOBAL ---
def get_carrito_context(request):
    """Calcula y retorna el contenido actual del carrito de compras guardado en la sesión del usuario."""
    carrito = request.session.get('carrito', {})
    if not isinstance(carrito, dict): carrito = {}
    productos, total, items = [], 0, 0
    for p_id, cant in carrito.items():
        p = Producto.objects.filter(id=p_id).first()
        if p:
            productos.append({'producto': p, 'cantidad': cant})
            total += (p.precio * cant); items += cant
    return {'productos_carrito': productos, 'total_carrito': total, 'total_items': items}

# --- AUTENTICACIÓN MEJORADA (EVITA ERRORES CSRF Y PERMITE LOGIN CON CORREO) ---
def login_view(request):
    """Maneja el inicio de sesión permitiendo ingresar tanto con el nombre de usuario como con el correo electrónico."""
    if request.method == 'POST':
        usuario_ingresado = request.POST.get('username')
        password_ingresada = request.POST.get('password')
        
        # Intento de autenticación estándar por nombre de usuario
        user = authenticate(request, username=usuario_ingresado, password=password_ingresada)
        
        if user is None:
            # Si falló, verificamos si el texto ingresado corresponde al correo electrónico de algún usuario
            try:
                user_obj = User.objects.get(email=usuario_ingresado)
                user = authenticate(request, username=user_obj.username, password=password_ingresada)
            except User.DoesNotExist:
                pass

        if user is not None:
            login(request, user)
            # Redirección inteligente: si es administrador va al dashboard, si es cliente va al catálogo
            return redirect('admin_dashboard' if user.is_staff else 'lista_productos')
        else:
            return render(request, 'inventario/login.html', {'error': 'Usuario o contraseña incorrectos.'})
            
    return render(request, 'inventario/login.html')

# --- REGISTRO CON CORREO Y CÉDULA ---
def registro(request):
    """Registra un nuevo usuario validando unicidad de username, email y cédula, y creando su Perfil asociado."""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        cedula = request.POST.get('cedula')
        password = request.POST.get('password1')
        password_confirm = request.POST.get('password2')

        if password == password_confirm:
            if User.objects.filter(username=username).exists():
                return render(request, 'inventario/registro.html', {'error': 'El nombre de usuario ya está en uso.'})
            if User.objects.filter(email=email).exists():
                return render(request, 'inventario/registro.html', {'error': 'El correo electrónico ya está registrado.'})
            if Perfil.objects.filter(cedula=cedula).exists():
                return render(request, 'inventario/registro.html', {'error': 'La cédula ya se encuentra registrada.'})

            # Creamos el usuario base de Django con el correo
            user = User.objects.create_user(username=username, email=email, password=password)
            
            # Creamos su perfil asociado con la cédula requerida para la factura automática
            Perfil.objects.create(user=user, cedula=cedula)
            
            return redirect('login')
        else:
            return render(request, 'inventario/registro.html', {'error': 'Las contraseñas no coinciden.'})

    return render(request, 'inventario/registro.html')

@login_required
def cerrar_sesion(request): 
    """Cierra la sesión activa del usuario y lo redirige al login."""
    logout(request) 
    return redirect('login')

# --- ADMINISTRACIÓN ---
@user_passes_test(lambda u: u.is_staff)
def admin_dashboard_view(request):
    """Panel de control del administrador con estadísticas de ventas, filtros de fecha y productos top."""
    productos_top = DetallePedido.objects.values('producto__nombre').annotate(total=Sum('cantidad')).order_by('-total')[:5]
    
    # Capturar parámetros de fecha enviados por GET desde el formulario del dashboard
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    # Filtrado base de pedidos generales
    pedidos_queryset = Pedido.objects.all().order_by('-id')

    if fecha_inicio:
        pedidos_queryset = pedidos_queryset.filter(fecha__date__gte=fecha_inicio)
    if fecha_fin:
        pedidos_queryset = pedidos_queryset.filter(fecha__date__lte=fecha_fin)

    # 1. Ventas agrupadas por mes (con el filtro de fecha aplicado si existe)
    ventas_mensuales = pedidos_queryset.annotate(mes=TruncMonth('fecha')).values('mes').annotate(total_mes=Sum('total'), cantidad=Count('id')).order_by('-mes')

    # 2. Pedidos individuales del mes actual (o del rango seleccionado)
    hoy = timezone.now()
    pedidos_mes_actual = Pedido.objects.filter(fecha__year=hoy.year, fecha__month=hoy.month).order_by('-fecha')

    context = {
        'pedidos': pedidos_queryset,
        'ventas_mensuales': ventas_mensuales,
        'pedidos_mes_actual': pedidos_mes_actual,
        'total_ventas': pedidos_queryset.aggregate(total=Sum('total'))['total'] or 0,
        'cantidad_pedidos': pedidos_queryset.count(),
        'producto_top': DetallePedido.objects.values('producto__nombre').annotate(v=Sum('cantidad')).order_by('-v').first(),
        'cliente_top': Pedido.objects.values('usuario__username').annotate(v=Count('id')).order_by('-v').first(),
        'productos_bajos': Producto.objects.filter(stock__lt=5),
        'labels': [p['producto__nombre'] for p in productos_top],
        'data': [p['total'] for p in productos_top],
        'fecha_inicio': fecha_inicio or '',
        'fecha_fin': fecha_fin or ''
    }
    return render(request, 'inventario/admin_dashboard.html', context)

@user_passes_test(lambda u: u.is_staff)
def exportar_csv(request):
    """Genera y descarga un archivo Excel (.xlsx) con el reporte completo de ventas de Medidental."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Reporte de Ventas"

    ws.append(['ID Pedido', 'Usuario', 'Fecha', 'Tipo Entrega', 'Método Pago', 'Estado', 'Total'])

    for p in Pedido.objects.all():
        ws.append([p.id, p.usuario.username, p.fecha.strftime('%Y-%m-%d %H:%M'), p.get_tipo_entrega_display(), p.get_metodo_pago_display(), p.estado, float(p.total)])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="reporte_ventas_medidental.xlsx"'
    wb.save(response)
    return response

# --- GESTIÓN DE ESTADOS DE PEDIDOS ---
@user_passes_test(lambda u: u.is_staff)
def cambiar_estado_pedido(request, pedido_id):
    """Permite al administrador actualizar el estado logístico de un pedido específico."""
    pedido = get_object_or_404(Pedido, id=pedido_id)
    if request.method == 'POST':
        nuevo_estado = request.POST.get('estado')
        if nuevo_estado in ['pendiente', 'pagado', 'en_camino', 'entregado', 'cancelado']:
            pedido.estado = nuevo_estado
            pedido.save()
    return redirect('admin_dashboard')

# --- GESTIÓN DE INVENTARIO CLIENTE ---
class ProductoAdminForm(ModelForm):
    class Meta:
        model = Producto
        fields = ['nombre', 'precio', 'stock', 'categoria', 'descripcion', 'imagen']

    def clean_precio(self):
        precio = self.cleaned_data.get('precio')
        if precio is not None and precio < 0:
            raise ValidationError("El precio no puede ser negativo.")
        return precio

    def clean_stock(self):
        stock = self.cleaned_data.get('stock')
        if stock is not None and stock < 0:
            raise ValidationError("El stock no puede ser negativo.")
        return stock

class CategoriaAdminForm(ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre']

@user_passes_test(lambda u: u.is_staff)
def gestionar_inventario_view(request):
    """Muestra la vista de gestión de inventario y categorías para el administrador."""
    context = {
        'productos': Producto.objects.all(),
        'categorias': Categoria.objects.all(),
    }
    return render(request, 'inventario/gestionar_inventario.html', context)

@user_passes_test(lambda u: u.is_staff)
def crear_producto_admin(request):
    """Procesa la creación de un nuevo producto en el inventario aplicando validaciones."""
    form = ProductoAdminForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.save()
        return redirect('gestionar_inventario')
    return render(request, 'inventario/form_generico.html', {'form': form, 'titulo': 'Añadir Producto'})

@user_passes_test(lambda u: u.is_staff)
def editar_producto_admin(request, producto_id):
    """Permite editar los datos de un producto existente en el inventario."""
    producto = get_object_or_404(Producto, id=producto_id)
    form = ProductoAdminForm(request.POST or None, request.FILES or None, instance=producto)
    if form.is_valid():
        form.save()
        return redirect('gestionar_inventario')
    return render(request, 'inventario/form_generico.html', {'form': form, 'titulo': 'Modificar Producto'})

@user_passes_test(lambda u: u.is_staff)
def eliminar_producto_admin(request, producto_id):
    """Realiza una baja lógica del producto estableciendo su stock en 0 para preservar relaciones con pedidos."""
    producto = get_object_or_404(Producto, id=producto_id)
    producto.stock = 0
    producto.save()
    return redirect('gestionar_inventario')

@user_passes_test(lambda u: u.is_staff)
def crear_categoria_admin(request):
    """Crea una nueva categoría para clasificar los productos."""
    form = CategoriaAdminForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('gestionar_inventario')
    return render(request, 'inventario/form_generico.html', {'form': form, 'titulo': 'Añadir Categoría'})

@user_passes_test(lambda u: u.is_staff)
def editar_categoria_admin(request, categoria_id):
    """Edita el nombre de una categoría existente."""
    categoria = get_object_or_404(Categoria, id=categoria_id)
    form = CategoriaAdminForm(request.POST or None, instance=categoria)
    if form.is_valid():
        form.save()
        return redirect('gestionar_inventario')
    return render(request, 'inventario/form_generico.html', {'form': form, 'titulo': 'Modificar Categoría'})

# --- PRODUCTOS Y CARRITO ---
@login_required
def lista_productos(request):
    """Muestra el catálogo de productos con opciones de búsqueda por texto y filtrado por categoría."""
    query = request.GET.get('q')
    categoria_id = request.GET.get('categoria')
    
    productos = Producto.objects.all()
    if query:
        productos = productos.filter(nombre__icontains=query)
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
    
    context = {
        'productos': productos,
        'categorias': Categoria.objects.all(),
        'query': query
    }
    return render(request, 'inventario/lista_productos.html', context)

@login_required
def detalle_producto(request, producto_id):
    """Muestra la vista detallada de un producto específico."""
    p = get_object_or_404(Producto, id=producto_id)
    return render(request, 'inventario/detalle_producto.html', {'producto': p})

@login_required
def agregar_al_carrito(request, producto_id):
    """Añade un producto al carrito de compras en la sesión y descuenta temporalmente el stock."""
    producto = get_object_or_404(Producto, id=producto_id)
    if producto.stock > 0:
        c = request.session.get('carrito', {}); c[str(producto_id)] = c.get(str(producto_id), 0) + 1
        producto.stock -= 1; producto.save(); request.session['carrito'] = c
    return HttpResponse(render_to_string('inventario/carrito_partial.html', get_carrito_context(request), request=request))

@login_required
def modificar_carrito(request, producto_id, accion):
    """Incrementa o disminuye la cantidad de un producto dentro del carrito dinámicamente."""
    producto = get_object_or_404(Producto, id=producto_id)
    c = request.session.get('carrito', {}); p_id = str(producto_id)
    if p_id in c:
        if accion == 'aumentar' and producto.stock > 0: c[p_id] += 1; producto.stock -= 1; producto.save()
        elif accion == 'disminuir':
            c[p_id] -= 1; producto.stock += 1; producto.save()
            if c[p_id] <= 0: del c[p_id]
    request.session['carrito'] = c
    return HttpResponse(render_to_string('inventario/carrito_partial.html', get_carrito_context(request), request=request))

@login_required
def eliminar_del_carrito(request, producto_id):
    """Elimina por completo un producto del carrito y devuelve su stock al inventario general."""
    producto = get_object_or_404(Producto, id=producto_id)
    c = request.session.get('carrito', {})
    if str(producto_id) in c:
        producto.stock += c[str(producto_id)]; producto.save(); del c[str(producto_id)]
    request.session['carrito'] = c
    return HttpResponse(render_to_string('inventario/carrito_partial.html', get_carrito_context(request), request=request))

@login_required
def limpiar_carrito(request): 
    """Vacía completamente el carrito de compras actual."""
    request.session['carrito'] = {} 
    return redirect('lista_productos')

# --- FACTURA / DETALLE DE PEDIDO (ACCESIBLE POR CLIENTE Y ADMIN) ---
@login_required
def detalle_pedido_cliente(request, pedido_id):
    """Muestra el comprobante o factura digital detallada de un pedido específico."""
    pedido = get_object_or_404(Pedido, id=pedido_id)
    
    # Seguridad: Si no es admin y el pedido no es suyo, lo redirigimos
    if not request.user.is_staff and pedido.usuario != request.user:
        return redirect('historial_pedidos')
    
    # Obtenemos el perfil del usuario para extraer la cédula
    perfil = Perfil.objects.filter(user=pedido.usuario).first()
    
    context = {
        'pedido': pedido,
        'perfil': perfil,
        'detalles': pedido.items.all()
    }
    return render(request, 'inventario/detalle_pedido_cliente.html', context)

# --- PROCESAR PAGO ---
@login_required
def procesar_checkout(request):
    """Procesa el pago de los productos en el carrito, generando un registro formal de Pedido y sus Detalles."""
    ctx = get_carrito_context(request)
    if not ctx['productos_carrito']: return redirect('lista_productos')
    
    if request.method == 'POST':
        tipo_entrega = request.POST.get('entrega')
        # Si es retiro en tienda, guardamos un texto por defecto; si es domicilio, guardamos la dirección escrita o la del GPS
        direccion = request.POST.get('direccion', '') if tipo_entrega == 'domicilio' else 'Retiro en Tienda'
        metodo_pago = request.POST.get('pago')
        
        pedido = Pedido.objects.create(
            usuario=request.user, 
            total=ctx['total_carrito'], 
            tipo_entrega=tipo_entrega,
            direccion_entrega=direccion,
            metodo_pago=metodo_pago, 
            estado='pendiente'
        )
        
        detalles = [DetallePedido.objects.create(pedido=pedido, producto=item['producto'], cantidad=item['cantidad'], precio_unitario=item['producto'].precio) for item in ctx['productos_carrito']]
        request.session['carrito'] = {}
        
        # Obtenemos el perfil para extraer la cédula
        perfil = Perfil.objects.filter(user=request.user).first()
        return render(request, 'inventario/finalizar_compra.html', {'pedido': pedido, 'detalles': detalles, 'perfil': perfil})
        
    return render(request, 'inventario/checkout.html', ctx)

@login_required
def historial_pedidos(request): 
    """Muestra el historial de compras realizadas por el usuario autenticado."""
    return render(request, 'inventario/historial.html', {'pedidos': Pedido.objects.filter(usuario=request.user)})

@login_required
def repetir_pedido(request, pedido_id): 
    """Redirige al catálogo de productos para repetir un pedido previo."""
    return redirect('lista_productos')