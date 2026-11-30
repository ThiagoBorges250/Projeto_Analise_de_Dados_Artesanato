import pandas as pd
from .validacao import _validar_colunas

def _numerico(serie):
    valores = pd.to_numeric(serie, errors="coerce").astype(float)
    return valores.where(valores.ge(0) & valores.lt(float("inf")))


def _texto(serie):
    return serie.astype("string").str.strip().replace("", pd.NA)


def preparar_vendas(brutas):
    """Valida a transação inteira antes de aplicar filtros de venda."""
    chave = ["id_venda", "item"]
    _validar_colunas(brutas, [*chave, "data_venda", "valor_rs", "venda_incompleta"])
    vendas = brutas.drop_duplicates().copy()
    for coluna in ("id_venda", "id_produto", "categoria_produto", "forma_pagamento", "venda_incompleta"):
        vendas[coluna] = _texto(vendas.get(coluna, pd.Series(pd.NA, index=vendas.index)))
    vendas["item"] = _texto(vendas["item"])
    vendas["data_venda"] = pd.to_datetime(vendas["data_venda"], errors="coerce").dt.normalize()
    vendas["valor_rs"] = _numerico(vendas["valor_rs"])

    flag = vendas["venda_incompleta"].str.lower()
    confirmadas = flag.isin(["nao", "não"])
    vendas_incompletas = vendas.loc[flag.isin(["sim"]), "id_venda"].nunique()
    linha_valida = vendas[chave + ["data_venda", "valor_rs"]].notna().all(axis=1)
    conflita = vendas.duplicated(chave, keep=False)
    dias_por_venda = vendas.groupby("id_venda")["data_venda"].transform("nunique")
    ids_invalidos = vendas.loc[~(confirmadas & linha_valida) | conflita | dias_por_venda.gt(1), "id_venda"]
    validas = vendas.loc[linha_valida & ~vendas["id_venda"].isin(ids_invalidos)].copy()

    validas["categoria_produto"] = validas["categoria_produto"].fillna("Sem categoria")
    validas["forma_pagamento"] = validas["forma_pagamento"].fillna("Não informado")
    for coluna in ("quantidade", "custo_produtos_vendidos_rs", "custo_unitario_rs"):
        validas[coluna] = _numerico(validas.get(coluna, pd.Series(float("nan"), index=validas.index)))
    validas["custo_item"] = validas["custo_produtos_vendidos_rs"].combine_first(
        validas["custo_unitario_rs"] * validas["quantidade"]
    )
    qualidade = {
        "incompletas": vendas_incompletas,
        "outras_excluidas": vendas["id_venda"].nunique() - validas["id_venda"].nunique() - vendas_incompletas,
        "sem_codigo": int(vendas["id_venda"].isna().sum()),
        "linhas_repetidas": len(brutas) - len(vendas),
    }
    return validas, qualidade


def preparar_estoque(bruto):
    chave = ["id_material", "data"]
    campos = ["categoria", "estoque_atual", "ponto_reposicao", "preco_unitario_rs"]
    _validar_colunas(bruto, chave)
    extras = ["unidades_usadas", "unidades_compradas", "previsao_consumo", "estoque_final_estimado"]
    estoque = bruto.reindex(columns=chave + campos + extras).copy()
    estoque["id_material"] = _texto(estoque["id_material"])
    estoque["data"] = pd.to_datetime(estoque["data"], errors="coerce")
    estoque["categoria"] = _texto(estoque["categoria"]).fillna("Sem categoria")
    for coluna in campos[1:] + extras:
        estoque[coluna] = _numerico(estoque[coluna])

    estoque = estoque.dropna(subset=chave).drop_duplicates()
    ambiguo = estoque.duplicated(chave, keep=False)
    estoque.loc[ambiguo, campos[1:] + extras] = float("nan")
    estoque.loc[ambiguo, "categoria"] = "Categoria a conferir"
    estoque["estoque_final_estimado"] = (estoque["estoque_atual"] + estoque["unidades_compradas"] - estoque["unidades_usadas"]).where(lambda x: x.ge(0))
    return estoque.drop_duplicates(chave).sort_values("data")


