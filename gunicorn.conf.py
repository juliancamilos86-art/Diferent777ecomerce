"""
Configuracion de gunicorn (v31). Gunicorn la lee solo al arrancar, porque el
archivo se llama gunicorn.conf.py y esta en la raiz del proyecto.

Antes: 1 proceso que atendia 1 pagina a la vez. Mientras esperaba a la base de
datos (Neon), todos los demas visitantes hacian fila.
Ahora: 2 procesos x 4 hilos = hasta 8 paginas a la vez. La espera a la base de
datos se reparte y la fila casi desaparece.

Todo se puede ajustar en Render > Environment sin tocar codigo:
  WEB_CONCURRENCY   procesos (2 en el plan gratis; 3-4 con mas memoria)
  GUNICORN_THREADS  hilos por proceso (4)
  GUNICORN_TIMEOUT  segundos antes de cortar una pagina colgada (60)
"""
import os

workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
worker_class = "gthread"
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "60"))
graceful_timeout = 30
keepalive = 5
# reinicia cada proceso de vez en cuando para que la memoria no crezca sin limite
max_requests = 1000
max_requests_jitter = 100
bind = "0.0.0.0:" + os.environ.get("PORT", "8000")
accesslog = "-"
errorlog = "-"
