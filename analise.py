"""Interface de compatibilidade para o painel e testes existentes."""
import pandas as pd
from pipeline.carregamento import carregar_vendas, carregar_estoque, ARQUIVO_VENDAS, ARQUIVO_ESTOQUE
from pipeline.transformacao import preparar_vendas, preparar_estoque
from services.indicadores import *
MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")

def numero(valor, casas=2):
    if pd.isna(valor):
        return "—"
    return f"{valor:,.{casas}f}".replace(",", "|").replace(".", ",").replace("|", ".")


def quantidade(valor):
    if pd.isna(valor):
        return "—"
    return numero(valor, 0 if float(valor).is_integer() else 2)


def brl(valor):
    return "—" if pd.isna(valor) else f"R$ {numero(valor)}"
