def sin_leer(request):
    usuario = getattr(request, "user", None)
    if not (usuario and usuario.is_authenticated):
        return {}
    return {"avisos_sin_leer": usuario.notificaciones.filter(leida=False).count()}
