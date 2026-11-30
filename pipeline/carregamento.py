from pathlib import Path
from .extracao import ler_csv_remoto, ler_local
from .transformacao import preparar_vendas, preparar_estoque

BASE = Path(__file__).resolve().parents[1] / 'dados'
ARQUIVO_VENDAS = BASE / 'vendas_organizadas_reduzida.xlsx'
ARQUIVO_ESTOQUE = BASE / 'estoque_materiais_final_reduzido.xlsx'

def carregar_vendas(caminho=ARQUIVO_VENDAS):
    return preparar_vendas(ler_local(caminho, vendas=True))

def carregar_estoque(caminho=ARQUIVO_ESTOQUE):
    return preparar_estoque(ler_local(caminho))

def carregar_remoto(tipo):
    if tipo == 'vendas':
        return preparar_vendas(ler_csv_remoto('vendas_organizadas.csv'))
    if tipo == 'estoque':
        return preparar_estoque(ler_csv_remoto('estoque_materiais.csv'))
    raise ValueError('Tipo de base desconhecido')
