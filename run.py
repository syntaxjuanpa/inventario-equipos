"""Punto de entrada del servidor de desarrollo y comandos de la aplicación."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config")
    from django.core.management import execute_from_command_line

    if len(sys.argv) == 1:
        args = ["runserver"]
    elif sys.argv[1].startswith("127.") or sys.argv[1].startswith("0.") or ":" in sys.argv[1]:
        args = ["runserver", *sys.argv[1:]]
    else:
        args = sys.argv[1:]
    execute_from_command_line([sys.argv[0], *args])


if __name__ == "__main__":
    main()
