from django.urls import path

from . import views

app_name = "publicaciones"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("p/<int:pk>/", views.detalle, name="detalle"),
    path("escribir/", views.Editor.as_view(), name="escribir"),
    path("editar/<int:pk>/", views.Editor.as_view(), name="editar"),
    path("retirar/<int:pk>/", views.retirar, name="retirar"),
    path("mis-textos/", views.MisTextos.as_view(), name="mis_textos"),
]
