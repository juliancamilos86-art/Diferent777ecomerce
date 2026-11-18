#!/usr/bin/env python
"""Utilidad de linea de comandos de Django para Diferent 777."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "diferent777.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. Verifica que este instalado y "
            "disponible en tu variable de entorno PYTHONPATH. "
            "Recuerda activar tu entorno virtual."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
