from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
import json
from django.http import JsonResponse
from core.models import Producto, Inventario, MovimientoInventario, Venta, DetalleVenta
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except:
            data = request.POST  # fallback por si acaso

        username = data.get('username')
        password = data.get('password')

        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            return JsonResponse({"success": True, "redirect": "/home"})
        else:
            return JsonResponse({"success": False, "error": "Usuario o contraseña incorrectos"})

    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('login')
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Avg, Q, F
from django.utils import timezone
from datetime import datetime, timedelta
import json

@login_required
def home(request):
    return render(request, 'home.html')

@login_required
def dashboard_data(request):
    """Devuelve datos para el dashboard"""
    try:
        # Fechas para filtros
        hoy = timezone.now().date()
        inicio_mes = hoy.replace(day=1)
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        
        # Estadísticas principales
        total_ventas = Venta.objects.filter(fecha__date=hoy).count()
        total_ingresos = Venta.objects.filter(fecha__date=hoy).aggregate(
            total=Sum(F('detalles__cantidad') * F('detalles__precio_unitario'))
        )['total'] or 0
        
        # Productos con stock bajo (menos de 10 unidades)
        productos_bajo_stock = Inventario.objects.filter(stock__lt=10).count()
        
        # Ventas del mes
        ventas_mes = Venta.objects.filter(fecha__month=hoy.month, fecha__year=hoy.year).count()
        
        # Datos para gráficos
        # Ventas últimos 7 días
        ventas_7_dias = []
        ingresos_7_dias = []
        fechas_7_dias = []
        
        for i in range(6, -1, -1):
            fecha = hoy - timedelta(days=i)
            ventas_dia = Venta.objects.filter(fecha__date=fecha).count()
            ingresos_dia = Venta.objects.filter(fecha__date=fecha).aggregate(
                total=Sum(F('detalles__cantidad') * F('detalles__precio_unitario'))
            )['total'] or 0
            
            ventas_7_dias.append(ventas_dia)
            ingresos_7_dias.append(float(ingresos_dia))
            fechas_7_dias.append(fecha.strftime('%d/%m'))
        
        # Productos más vendidos (top 5)
        productos_top = DetalleVenta.objects.values(
            'producto__nombre'
        ).annotate(
            total_vendido=Sum('cantidad')
        ).order_by('-total_vendido')[:5]
        
        productos_nombres = [p['producto__nombre'] for p in productos_top]
        productos_cantidades = [p['total_vendido'] for p in productos_top]
        
        # Últimas ventas
        ultimas_ventas = Venta.objects.select_related('usuario').order_by('-fecha')[:5]
        ventas_recientes = []
        
        for venta in ultimas_ventas:
            ventas_recientes.append({
                'id': venta.id,
                'fecha': venta.fecha.strftime('%H:%M'),
                'usuario': venta.usuario.username if venta.usuario else 'Anónimo',
                'total': float(venta.total())
            })
        
        # Productos con stock crítico
        stock_critico = Inventario.objects.filter(stock__lt=5).select_related('producto')[:5]
        productos_criticos = []
        
        for inv in stock_critico:
            productos_criticos.append({
                'nombre': inv.producto.nombre,
                'stock': inv.stock,
                'nivel': 'CRÍTICO' if inv.stock < 3 else 'BAJO'
            })
        
        return JsonResponse({
            'success': True,
            'stats': {
                'ventas_hoy': total_ventas,
                'ingresos_hoy': float(total_ingresos),
                'stock_bajo': productos_bajo_stock,
                'ventas_mes': ventas_mes,
                'fecha_actual': hoy.strftime('%d/%m/%Y')
            },
            'charts': {
                'ventas_7_dias': {
                    'fechas': fechas_7_dias,
                    'ventas': ventas_7_dias,
                    'ingresos': ingresos_7_dias
                },
                'productos_top': {
                    'nombres': productos_nombres,
                    'cantidades': productos_cantidades
                }
            },
            'recent': {
                'ventas': ventas_recientes,
                'stock_critico': productos_criticos
            }
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def dashboard_filter(request):
    """Filtra datos del dashboard por fecha"""
    try:
        data = json.loads(request.body)
        fecha_inicio = datetime.strptime(data.get('fecha_inicio'), '%Y-%m-%d').date()
        fecha_fin = datetime.strptime(data.get('fecha_fin'), '%Y-%m-%d').date()
        
        # Estadísticas filtradas
        total_ventas = Venta.objects.filter(
            fecha__date__range=[fecha_inicio, fecha_fin]
        ).count()
        
        total_ingresos = Venta.objects.filter(
            fecha__date__range=[fecha_inicio, fecha_fin]
        ).aggregate(
            total=Sum(F('detalles__cantidad') * F('detalles__precio_unitario'))
        )['total'] or 0
        
        # Ventas por día en el rango
        ventas_por_dia = []
        ingresos_por_dia = []
        fechas_rango = []
        
        current_date = fecha_inicio
        while current_date <= fecha_fin:
            ventas_dia = Venta.objects.filter(fecha__date=current_date).count()
            ingresos_dia = Venta.objects.filter(fecha__date=current_date).aggregate(
                total=Sum(F('detalles__cantidad') * F('detalles__precio_unitario'))
            )['total'] or 0
            
            ventas_por_dia.append(ventas_dia)
            ingresos_por_dia.append(float(ingresos_dia))
            fechas_rango.append(current_date.strftime('%d/%m'))
            
            current_date += timedelta(days=1)
        
        return JsonResponse({
            'success': True,
            'stats': {
                'ventas_periodo': total_ventas,
                'ingresos_periodo': float(total_ingresos)
            },
            'charts': {
                'ventas_rango': {
                    'fechas': fechas_rango,
                    'ventas': ventas_por_dia,
                    'ingresos': ingresos_por_dia
                }
            }
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Producto, Inventario
import json

def productos(request):
    # Si es AJAX -> devolver JSON
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        productos = list(
            Producto.objects.all().values(
                "id", "nombre", "precio", "costo", "activo", "descripcion"
            )
        )
        return JsonResponse({"data": productos}, safe=False)
    
    # Si es vista normal -> cargar HTML
    return render(request, "productos.html")

# AÑADE ESTA VISTA NUEVA
def productos_detail(request, pk):
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        try:
            producto = Producto.objects.filter(id=pk).values(
                "id", "nombre", "precio", "costo", "activo", "descripcion"
            ).first()
            
            if producto:
                return JsonResponse({"success": True, "producto": producto})
            else:
                return JsonResponse({"success": False, "error": "Producto no encontrado"}, status=404)
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)}, status=400)
    
    return JsonResponse({"error": "Solo AJAX permitido"}, status=400)

@csrf_exempt
def productos_create(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            
            producto = Producto.objects.create(
                nombre=data["nombre"],
                precio=float(data["precio"]),
                costo=float(data["costo"]),
                descripcion=data.get("descripcion", ""),
                activo=data.get("activo", True)
            )
            
            Inventario.objects.create(producto=producto, stock=0)
            
            return JsonResponse({"success": True, "id": producto.id})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    
    return JsonResponse({"error": "Método no permitido"}, status=405)

@csrf_exempt
def productos_update(request, pk):
    if request.method == "POST":
        try:
            producto = get_object_or_404(Producto, id=pk)
            data = json.loads(request.body)
            
            producto.nombre = data["nombre"]
            producto.precio = float(data["precio"])
            producto.costo = float(data["costo"])
            producto.descripcion = data.get("descripcion", "")
            producto.activo = data.get("activo", True)
            producto.save()
            
            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    
    return JsonResponse({"error": "Método no permitido"}, status=405)

@csrf_exempt
def productos_delete(request, pk):
    if request.method == "POST":
        try:
            producto = get_object_or_404(Producto, id=pk)
            producto.delete()
            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    
    return JsonResponse({"error": "Método no permitido"}, status=405)


def inventario_view(request):
    return render(request, "inventario.html")


from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
import json

from .models import Producto, Inventario, MovimientoInventario


# ======================================================
#   LISTAR INVENTARIO (Página + JSON para DataTable)
# ======================================================
@login_required
def inventario_list(request):

    if request.headers.get("x-requested-with") == "XMLHttpRequest":

        inventarios = Inventario.objects.select_related("producto").all()

        data = [
            {
                "producto": inv.producto.nombre,
                "stock": inv.stock,
                "producto_id": inv.producto.id
            }
            for inv in inventarios
        ]

        return JsonResponse({"data": data})

    return render(request, "inventario.html")


# ======================================================
#   REGISTRAR MOVIMIENTO DE INVENTARIO (AJAX POST)
# ======================================================
@csrf_exempt
@login_required
def registrar_movimiento(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Método no permitido"})

    try:
        data = json.loads(request.body)
        producto_id = data.get("producto")
        cantidad = int(data.get("cantidad"))
        tipo = data.get("tipo")
        motivo = data.get("motivo", "")

        producto = Producto.objects.get(id=producto_id)

        # Crear inventario si no existe
        inventario, created = Inventario.objects.get_or_create(producto=producto)

        # === LÓGICA DE MOVIMIENTOS ===
        if tipo == "ENTRADA":
            inventario.stock += cantidad

        elif tipo == "SALIDA":
            if cantidad > inventario.stock:
                return JsonResponse({"success": False, "error": "Stock insuficiente"})
            inventario.stock -= cantidad

        elif tipo == "AJUSTE":
            inventario.stock = cantidad  # Ajuste establece el valor exacto

        inventario.save()

        # Registrar movimiento
        MovimientoInventario.objects.create(
            producto=producto,
            tipo=tipo,
            cantidad=cantidad,
            motivo=motivo,
            usuario=request.user,
        )

        return JsonResponse({"success": True})

    except Producto.DoesNotExist:
        return JsonResponse({"success": False, "error": "Producto no encontrado"})

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})
from django.http import JsonResponse
from .models import Producto

def productos_list_json(request):
    productos = list(
        Producto.objects.filter(activo=True).values("id", "nombre")
    )
    return JsonResponse({"data": productos})
def movimientos_list(request):
    return render(request, "movimientos.html")

from django.http import JsonResponse
from .models import MovimientoInventario
from django.utils.timezone import localtime

def movimientos_json(request):
    movimientos = MovimientoInventario.objects.select_related("producto", "usuario").order_by("-fecha")

    data = []
    for m in movimientos:
        data.append({
            "producto": m.producto.nombre,
            "tipo": m.tipo,
            "cantidad": m.cantidad,
            "motivo": m.motivo or "",
            "usuario": m.usuario.username if m.usuario else "—",
            "fecha": localtime(m.fecha).strftime("%d/%m/%Y %H:%M")
        })

    return JsonResponse({"data": data})
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET, require_http_methods
import json
from .models import Producto, Venta, DetalleVenta, MovimientoInventario, Inventario

@login_required
def ventas_list(request):
    return render(request, 'ventas.html')

@login_required
@require_GET
def ventas_json(request):
    ventas = Venta.objects.all().order_by('-fecha').select_related('usuario')
    
    data = []
    for v in ventas:
        detalles_count = v.detalles.count()
        data.append({
            "id": v.id,
            "usuario": v.usuario.username if v.usuario else "Desconocido",
            "fecha": v.fecha.strftime('%Y-%m-%d %H:%M'),
            "productos_count": detalles_count,
            "total": float(v.total())
        })
    
    return JsonResponse({"data": data})

@login_required
@require_http_methods(["GET"])
def ventas_detalle_json(request, venta_id):
    try:
        venta = Venta.objects.get(id=venta_id)
        detalles = DetalleVenta.objects.filter(venta=venta).select_related('producto')
        
        detalles_data = []
        for d in detalles:
            detalles_data.append({
                "producto": d.producto.nombre if d.producto else "Producto eliminado",
                "cantidad": d.cantidad,
                "precio_unitario": float(d.precio_unitario),
                "subtotal": float(d.subtotal())
            })
        
        return JsonResponse({
            "success": True,
            "venta": {
                "id": venta.id,
                "fecha": venta.fecha.strftime('%Y-%m-%d %H:%M:%S'),
                "usuario": venta.usuario.username if venta.usuario else "Desconocido",
                "total": float(venta.total())
            },
            "detalles": detalles_data
        })
    except Venta.DoesNotExist:
        return JsonResponse({"success": False, "error": "Venta no encontrada"})

@login_required
@csrf_exempt
@require_POST
def ventas_create(request):
    if request.headers.get('x-requested-with') != 'XMLHttpRequest':
        return JsonResponse({"success": False, "error": "Petición no válida"})
    
    try:
        payload = json.loads(request.body)
        productos_data = payload.get("productos", [])
        
        if not productos_data:
            return JsonResponse({"success": False, "error": "No hay productos en la venta"})
        
        # Crear la venta
        venta = Venta.objects.create(usuario=request.user)
        
        # Procesar cada producto
        for item in productos_data:
            producto_id = item.get("producto_id")
            cantidad = int(item.get("cantidad", 0))
            precio_unitario = float(item.get("precio_unitario", 0))
            
            if cantidad <= 0:
                continue
            
            try:
                producto = Producto.objects.get(id=producto_id)
                
                # Crear detalle de venta
                DetalleVenta.objects.create(
                    venta=venta,
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=precio_unitario
                )
                
                # Actualizar inventario
                try:
                    inventario = Inventario.objects.get(producto=producto)
                    if inventario.stock >= cantidad:
                        inventario.stock -= cantidad
                        inventario.save()
                        
                        # Registrar movimiento de inventario
                        MovimientoInventario.objects.create(
                            producto=producto,
                            tipo='SALIDA',
                            cantidad=cantidad,
                            motivo=f"Venta #{venta.id}",
                            usuario=request.user
                        )
                    else:
                        # Si no hay suficiente stock, revertir la venta
                        venta.delete()
                        return JsonResponse({
                            "success": False, 
                            "error": f"Stock insuficiente para {producto.nombre}"
                        })
                        
                except Inventario.DoesNotExist:
                    # Si no existe inventario, crearlo con stock 0
                    Inventario.objects.create(producto=producto, stock=0)
                    
            except Producto.DoesNotExist:
                continue
        
        return JsonResponse({
            "success": True, 
            "venta_id": venta.id,
            "message": "Venta registrada exitosamente"
        })
        
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})

@login_required
@csrf_exempt
@require_http_methods(["DELETE"])
def ventas_delete(request, venta_id):
    if request.headers.get('x-requested-with') != 'XMLHttpRequest':
        return JsonResponse({"success": False, "error": "Petición no válida"})
    
    try:
        venta = Venta.objects.get(id=venta_id)
        detalles = venta.detalles.all()
        
        # Restaurar stock
        for detalle in detalles:
            if detalle.producto:
                try:
                    inventario = Inventario.objects.get(producto=detalle.producto)
                    inventario.stock += detalle.cantidad
                    inventario.save()
                    
                    # Registrar movimiento de ajuste
                    MovimientoInventario.objects.create(
                        producto=detalle.producto,
                        tipo='ENTRADA',
                        cantidad=detalle.cantidad,
                        motivo=f"Reversión venta #{venta_id}",
                        usuario=request.user
                    )
                except Inventario.DoesNotExist:
                    Inventario.objects.create(
                        producto=detalle.producto, 
                        stock=detalle.cantidad
                    )
        
        venta.delete()
        return JsonResponse({"success": True, "message": "Venta eliminada correctamente"})
        
    except Venta.DoesNotExist:
        return JsonResponse({"success": False, "error": "Venta no encontrada"})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})

@login_required
@require_GET
def productos_list(request):
    """Devuelve lista de productos con stock para el select"""
    productos = Producto.objects.filter(activo=True).select_related('inventario')
    
    data = []
    for p in productos:
        stock = p.inventario.stock if hasattr(p, 'inventario') else 0
        data.append({
            "id": p.id,
            "nombre": p.nombre,
            "precio": float(p.precio),
            "stock": stock
        })
    
    return JsonResponse({"data": data})