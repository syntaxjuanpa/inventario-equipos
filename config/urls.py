from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("inventario.api.urls")),
    # path("", include("inventario.web.urls")),   # vistas HTML (MVC), siguiente paso
]
