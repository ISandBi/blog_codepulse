"""Prueba de carga sencilla, sin dependencias. Úsala solo contra tu propio servidor.

    python scripts/prueba_carga.py http://127.0.0.1:8000 correo@x.mx "contraseña" -c 20 -s 30

Apunta directo a Gunicorn: a través de nginx, el límite por IP la frenaría.
"""
import argparse
import http.client
import itertools
import re
import statistics
import threading
import time
from http.cookies import SimpleCookie
from urllib.parse import urlencode, urlsplit

RUTAS = ["/", "/grupos/", "/explorar/?q=django", "/avisos/"]


def pedir(conexion, metodo, ruta, galletas, cuerpo=None):
    cabeceras = {
        "Host": "localhost",
        "X-Forwarded-Proto": "https",
        "Referer": "https://localhost/",
        "Cookie": "; ".join(f"{k}={v}" for k, v in galletas.items()),
    }
    if cuerpo:
        cabeceras["Content-Type"] = "application/x-www-form-urlencoded"
    conexion.request(metodo, ruta, cuerpo, cabeceras)
    respuesta = conexion.getresponse()
    for valor in respuesta.headers.get_all("Set-Cookie") or []:
        galletas.update({k: m.value for k, m in SimpleCookie(valor).items()})
    return respuesta.status, respuesta.read().decode("utf-8", "replace")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base")
    p.add_argument("correo")
    p.add_argument("clave")
    p.add_argument("-c", "--concurrencia", type=int, default=20)
    p.add_argument("-s", "--segundos", type=int, default=30)
    a = p.parse_args()
    destino = urlsplit(a.base)

    def conectar():
        return http.client.HTTPConnection(destino.hostname, destino.port or 80, timeout=30)

    galletas, conexion = {}, conectar()
    _, pagina = pedir(conexion, "GET", "/cuenta/entrar/", galletas)
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', pagina).group(1)
    datos = urlencode({"csrfmiddlewaretoken": token, "username": a.correo, "password": a.clave})
    conexion.close()
    estado, _ = pedir(conectar(), "POST", "/cuenta/entrar/", galletas, datos)
    if estado != 302:
        raise SystemExit(f"No se pudo iniciar sesión (respuesta {estado}).")

    fin = time.monotonic() + a.segundos
    tiempos = {r: [] for r in RUTAS}
    errores = []

    def trabajar(n):
        propias = dict(galletas)
        for i in itertools.count(n):
            if time.monotonic() >= fin:
                return
            ruta = RUTAS[i % len(RUTAS)]
            inicio = time.monotonic()
            try:
                conexion = conectar()
                estado, _ = pedir(conexion, "GET", ruta, propias)
                conexion.close()
            except OSError as error:
                errores.append(str(error))
                continue
            if estado == 200:
                tiempos[ruta].append(time.monotonic() - inicio)
            else:
                errores.append(str(estado))

    hilos = [threading.Thread(target=trabajar, args=(n,)) for n in range(a.concurrencia)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()

    total = sum(map(len, tiempos.values()))
    print(f"{total} páginas correctas, {len(errores)} errores, {total / a.segundos:.1f} páginas/segundo")
    for ruta, t in tiempos.items():
        if len(t) > 1:
            c = statistics.quantiles(t, n=20)
            print(f"  {ruta:24} mediana {statistics.median(t) * 1000:5.0f} ms   95%: {c[18] * 1000:5.0f} ms")


if __name__ == "__main__":
    main()
