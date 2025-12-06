from django.contrib import admin
from .models import Producto, Inventario, MovimientoInventario, Venta, DetalleVenta


admin.site.register(Producto)
admin.site.register(Inventario)
admin.site.register(MovimientoInventario)
admin.site.register(Venta)
admin.site.register(DetalleVenta)
