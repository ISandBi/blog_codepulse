class PoliticaDeContenido:
    """Solo se cargan recursos propios: limita el daño de un posible XSS."""

    POLITICA = (
        "default-src 'self'; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", self.POLITICA)
        return response
