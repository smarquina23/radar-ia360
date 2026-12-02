"""Formato de cifras en español, compartido por la app, el scoring y los informes."""


def euros(x: float) -> str:
    return f"{x:,.0f} €".replace(",", ".")


def horas(x: float) -> str:
    return f"{x:,.0f} h".replace(",", ".")


def meses(x: float | None) -> str:
    if x is None:
        return "sin retorno"
    if x < 1:
        return "menos de 1 mes"
    return "1 mes" if round(x) == 1 else f"{x:.0f} meses"


def euros_corto(x: float) -> str:
    """Para tarjetas KPI estrechas: 222.400 € → «222 k€»; 1.250.000 € → «1,25 M€»."""
    if abs(x) >= 1_000_000:
        return f"{x / 1_000_000:.2f} M€".replace(".", ",")
    if abs(x) >= 10_000:
        return f"{x / 1000:.0f} k€"
    return euros(x)
