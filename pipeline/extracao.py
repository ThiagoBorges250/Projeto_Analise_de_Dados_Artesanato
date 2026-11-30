from pathlib import Path
from urllib.request import urlopen
from io import BytesIO
import pandas as pd

BASE = 'https://raw.githubusercontent.com/ThiagoBorges250/Projeto_Analise_de_Dados_Artesanato/main/'

def ler_csv_remoto(nome):
    with urlopen(BASE + nome, timeout=15) as resposta:
        return pd.read_csv(BytesIO(resposta.read()))

def ler_local(caminho, vendas=False):
    caminho = Path(caminho)
    if caminho.suffix.lower() == '.csv':
        return pd.read_csv(caminho)
    return pd.read_excel(caminho, **({'sheet_name': 'Vendas'} if vendas else {}))
