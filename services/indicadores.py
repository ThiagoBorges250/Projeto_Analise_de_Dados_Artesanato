import pandas as pd

PERIODICIDADES = {"Semana": "W-SUN", "Mês": "M", "Trimestre": "Q"}


def filtrar_vendas(vendas, periodo, categorias=(), pagamentos=()):
    if not isinstance(periodo, (tuple, list)) or len(periodo) != 2:
        return vendas.iloc[:0]
    inicio, fim = map(pd.Timestamp, periodo)
    selecionadas = vendas["data_venda"].between(inicio, fim)
    if categorias:
        selecionadas &= vendas["categoria_produto"].isin(categorias)
    if pagamentos:
        selecionadas &= vendas["forma_pagamento"].isin(pagamentos)
    return vendas.loc[selecionadas]


def vendas_resumo(vendas):
    receita = vendas["valor_rs"].sum()
    transacoes = vendas["id_venda"].nunique()
    return {
        "faturamento": receita,
        "total_vendas": transacoes,
        "itens_registrados": len(vendas),
        "ticket_medio": receita / transacoes if transacoes else None,
        "quantidade": soma_completa(vendas["quantidade"]),
        "lucro_bruto": receita - vendas["custo_item"].sum()
        if not vendas.empty and vendas["custo_item"].notna().all() else None,
    }


def vendas_por_periodo(vendas, periodo, periodicidade):
    frequencia = PERIODICIDADES[periodicidade]
    agrupados = vendas.groupby(vendas["data_venda"].dt.to_period(frequencia))
    serie = agrupados.agg(faturamento=("valor_rs", "sum"), vendas=("id_venda", "nunique"))
    calendario = pd.period_range(*periodo, freq=frequencia)
    serie = serie.reindex(calendario)
    serie.index.name = "periodo"
    return serie.reset_index()


def ranking_produtos(vendas):
    produtos = vendas.dropna(subset=["id_produto"])
    campo = "quantidade" if soma_completa(vendas["quantidade"]) is not None else "registros"
    ranking = produtos.groupby("id_produto", as_index=False).agg(
        categoria=("categoria_produto", "first"),
        faturamento=("valor_rs", "sum"),
        quantidade=("quantidade", soma_completa),
        registros=("id_venda", "size"),
    )
    return ranking.sort_values([campo, "id_produto"], ascending=[False, True]), campo


def ultimo_estoque(historico, ate, categorias=()):
    if ate is None:
        posicao = historico.iloc[:0].copy()
    else:
        dias = historico["data"].dt.normalize()
        posicao = historico.loc[dias.le(pd.Timestamp(ate))].drop_duplicates("id_material", keep="last").copy()
    if categorias:
        posicao = posicao.loc[posicao["categoria"].isin(categorias)].copy()

    saldo = posicao["estoque_atual"]
    minimo = posicao["ponto_reposicao"]
    posicao["esgotado"] = saldo.eq(0)
    posicao["baixo"] = saldo.lt(minimo)
    posicao["atencao"] = saldo.eq(minimo) & saldo.gt(0)
    posicao["situacao"] = "Normal"
    posicao.loc[saldo.isna() | minimo.isna(), "situacao"] = "Conferir dados"
    posicao.loc[posicao["baixo"], "situacao"] = "Crítico"
    posicao.loc[posicao["atencao"], "situacao"] = "Atenção"
    posicao.loc[posicao["esgotado"], "situacao"] = "Esgotado"
    posicao["faltam"] = (minimo - saldo).clip(lower=0)
    posicao["valor_rs"] = (saldo * posicao["preco_unitario_rs"]).mask(saldo.eq(0), 0)
    posicao["prioridade"] = posicao["situacao"].map({
        "Esgotado": 0, "Crítico": 1, "Conferir dados": 2, "Atenção": 3, "Normal": 4,
    })
    return posicao.sort_values(
        ["prioridade", "faltam", "id_material"], ascending=[True, False, True]
    )


def soma_completa(serie):
    if not serie.empty and serie.notna().all():
        return serie.sum()
    return None


