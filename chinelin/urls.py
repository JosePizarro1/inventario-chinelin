
from django.contrib import admin
from django.urls import path
from core.views import *

urlpatterns = [
    path('admin/', admin.site.urls),
        # Login en la raíz "/"
    path('', login_view, name='login'),
    path('home/', home, name='home'),
    path('dashboard/data/', dashboard_data, name='dashboard_data'),
    path('dashboard/filter/', dashboard_filter, name='dashboard_filter'),
    # Logout
    path('logout/', logout_view, name='logout'),

    path("productos/",productos, name="productos"),
    path("productos/<int:pk>/", productos_detail, name="productos_detail"),  # NUEVA
    path("productos/create/", productos_create, name="productos_create"),
    path("productos/update/<int:pk>/", productos_update, name="productos_update"),
    path("productos/delete/<int:pk>/", productos_delete, name="productos_delete"),

    path("inventario/", inventario_list, name="inventario_list"),
    path("inventario/movimiento/", registrar_movimiento, name="inventario_movimiento"),

    path("list/", productos_list_json, name="productos_list_json"),

    path("movimientos/", movimientos_list, name="movimientos_list"),
    path("movimientos/json/", movimientos_json, name="movimientos_json"),

   path('ventas/', ventas_list, name='ventas_list'),
    path('ventas/json/', ventas_json, name='ventas_json'),
    path('ventas/create/', ventas_create, name='ventas_create'),
    path('ventas/delete/<int:venta_id>/', ventas_delete, name='ventas_delete'),
    path('ventas/detalle/<int:venta_id>/', ventas_detalle_json, name='ventas_detalle'),
    path('productos/list/', productos_list, name='productos_list'),

]
