"""Главная точка входа для приложения"""

from valutatrade_hub.cli.interface import CLI


def main() -> None:
    cli = CLI()
    cli.run()


if __name__ == "__main__":
    main()
