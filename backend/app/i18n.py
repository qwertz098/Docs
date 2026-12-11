"""Server messages are English (conventions); the UI translates. `tr` keeps the MiniERP call style."""


def tr(text: str, *args) -> str:
    return text.format(*args) if args else text
