from html import escape
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pipeline import carregar_remoto
from analise import (
    ARQUIVO_ESTOQUE,
    ARQUIVO_VENDAS,
    MESES,
    brl,
    carregar_estoque,
    carregar_vendas,
    filtrar_vendas,
    numero,
    quantidade,
    ranking_produtos,
    soma_completa,
    ultimo_estoque,
    vendas_por_periodo,
    vendas_resumo,
)

VERDE = "#246255"
TERRA = "#AC4D30"
GRADE = "#e8e1d4"
VENDAS = "Análise de Vendas"
ESTOQUE = "Gestão de Estoque"
INSIGHTS = "Insights e Recomendações"


@st.cache_data(ttl=3600, show_spinner=False)
def ler_remoto(tipo):
    return carregar_remoto(tipo)

@st.cache_data(max_entries=4, show_spinner=False)
def ler_vendas(arquivo, versao):
    return carregar_vendas(arquivo)

@st.cache_data(max_entries=4, show_spinner=False)
def ler_estoque(arquivo, versao):
    return carregar_estoque(arquivo)


def abrir_base(arquivo, leitor, nome):
    try:
        resultado = ler_remoto(nome)
        st.caption("Fonte: GitHub · atualização a cada hora")
        return resultado
    except (OSError, ValueError) as erro:
        st.warning("GitHub indisponível ou base inválida. Usando a cópia histórica local.")
        with st.expander("Detalhes da leitura remota"):
            st.code(str(erro))
    try:
        info = arquivo.stat()
        return leitor(arquivo, (info.st_mtime_ns, info.st_size))
    except (OSError, ValueError, BadZipFile) as erro:
        st.error(f"Não foi possível abrir a base de {nome}.")
        return None


def cabecalho(titulo, descricao):
    st.html(
        f'<header class="capa"><h1>{escape(titulo)}</h1>'
        f'<p>{escape(descricao)}</p></header>'
    )


def indicadores(*cards):
    partes = []
    for rotulo, valor, nota in cards:
        partes.append(
            '<div class="indicador">'
            f'<dt>{escape(rotulo)}</dt><dd>{escape(valor)}</dd>'
            f'<dd class="nota">{escape(nota)}</dd></div>'
        )
    st.html('<dl class="indicadores">' + "".join(partes) + "</dl>")


def memorizar_filtro(chave):
    st.session_state[chave] = st.session_state[f"_{chave}"]


def filtro(widget, rotulo, chave, padrao, valido, parametro="value", **opcoes):
    valor = st.session_state.get(chave, padrao)
    if not valido(valor):
        valor = padrao
        st.session_state[chave] = valor
        st.session_state.pop(f"_{chave}", None)
    return widget(
        rotulo, key=f"_{chave}", on_change=memorizar_filtro, args=(chave,),
        **{parametro: valor}, **opcoes,
    )


def filtro_lista(rotulo, chave, opcoes, placeholder):
    return filtro(
        st.multiselect, rotulo, chave, [], lambda valores: set(valores).issubset(opcoes),
        parametro="default", options=opcoes, placeholder=placeholder,
    )


def filtros_vendas(base, detalhado=False):
    minimo = base["data_venda"].min().date()
    maximo = base["data_venda"].max().date()
    with st.container(key="filtros-vendas"):
        st.subheader("Filtros de vendas")
        periodo = filtro(
            st.date_input, "Período das vendas", "periodo_vendas", (minimo, maximo),
            lambda datas: all(minimo <= dia <= maximo for dia in datas),
            min_value=minimo, max_value=maximo, format="DD/MM/YYYY",
        )
        categorias = pagamentos = ()
        escala = "Mês"
        if detalhado:
            produtos, meios, tempo = st.columns([2, 2, 1])
            with produtos:
                categorias = filtro_lista(
                    "Tipos de peça", "tipos_peca", sorted(base["categoria_produto"].unique()), "Todos os tipos"
                )
            with meios:
                pagamentos = filtro_lista(
                    "Forma de pagamento", "pagamento", sorted(base["forma_pagamento"].unique()), "Todas as formas"
                )
            with tempo:
                escala = st.selectbox("Agrupar por", ("Mês", "Semana", "Trimestre"))
    return filtrar_vendas(base, periodo, categorias, pagamentos), periodo, escala


def filtros_estoque(historico, detalhado=False):
    minimo = historico["data"].min().date()
    maximo = historico["data"].max().date()
    with st.container(key="filtros-estoque"):
        st.subheader("Filtros de estoque")
        ate = filtro(
            st.date_input, "Posição do estoque em", "data_estoque", maximo,
            lambda dia: dia is not None and minimo <= dia <= maximo,
            min_value=minimo, max_value=maximo, format="DD/MM/YYYY",
            help="Mostra o último saldo registrado até a data escolhida, por material.",
        )
        categorias = ()
        if detalhado:
            categorias = filtro_lista(
                "Categorias de materiais", "categorias_estoque",
                sorted(historico["categoria"].unique()), "Todas as categorias"
            )
        posicao = ultimo_estoque(historico, ate, categorias)
        material = None
        if detalhado and not posicao.empty:
            nomes = posicao.set_index("id_material")["categoria"]
            material = st.selectbox(
                "Material para ver no gráfico", nomes.index.to_list(),
                format_func=lambda codigo: f"{nomes[codigo]} · {codigo}",
            )
    return posicao, ate, material


def recorte_vendas(detalhado=False):
    resultado = abrir_base(ARQUIVO_VENDAS, ler_vendas, "vendas")
    if resultado is None:
        return None, (), "Mês", {}
    base, qualidade = resultado
    if base.empty:
        st.info("A planilha não tem vendas válidas disponíveis.")
        return base, (), "Mês", qualidade
    selecionadas, periodo, escala = filtros_vendas(base, detalhado)
    if len(periodo) != 2:
        st.info("Selecione a data inicial e a final para atualizar as vendas.")
        return None, periodo, escala, qualidade
    return selecionadas, periodo, escala, qualidade


def recorte_estoque(detalhado=False):
    historico = abrir_base(ARQUIVO_ESTOQUE, ler_estoque, "estoque")
    if historico is None:
        return None, None, None, None
    if historico.empty:
        st.info("A planilha não tem registros de estoque com código e data.")
        return historico, ultimo_estoque(historico, None), None, None
    posicao, ate, material = filtros_estoque(historico, detalhado)
    return historico, posicao, ate, material


def grafico(figura, altura=290, **opcoes):
    figura.update_layout(
        template="plotly_white", height=altura, margin=dict(l=14, r=18, b=12, t=16),
        font=dict(family="Arial, sans-serif", color="#233d38", size=12),
        paper_bgcolor="#fffcf6", plot_bgcolor="#fffcf6", separators=",.",
        hovermode="closest", **opcoes,
    )
    figura.update_xaxes(showgrid=False, automargin=True, fixedrange=True)
    figura.update_yaxes(gridcolor=GRADE, automargin=True, fixedrange=True)
    st.plotly_chart(figura, theme=None, config={"displayModeBar": False})


def rotulo_periodo(periodo, escala):
    data = periodo.start_time
    if escala == "Semana":
        fim = periodo.end_time
        return f"{data:%d/%m/%Y} a {fim:%d/%m/%Y}"
    if escala == "Trimestre":
        return f"{periodo.quarter}º trim. de {data.year}"
    return f"{MESES[data.month - 1]}/{data.year}"


def evolucao(vendas, periodo, escala, campo):
    if vendas.empty:
        st.info("Nenhuma venda válida neste recorte.")
        return
    serie = vendas_por_periodo(vendas, periodo, escala)
    moeda = campo == "faturamento"
    datas = serie["periodo"].dt.start_time
    rotulos = [rotulo_periodo(p, escala) for p in serie["periodo"]]
    valores = [brl(v) if moeda else f"{numero(v, 0)} vendas" for v in serie[campo]]
    fig = go.Figure(go.Scatter(
        x=datas, y=serie[campo], customdata=list(zip(rotulos, valores)), mode="lines+markers",
        line=dict(color=TERRA if moeda else VERDE, width=3), marker=dict(size=6),
        hovertemplate="%{customdata[0]}<br><b>%{customdata[1]}</b><extra></extra>", connectgaps=False,
    ))
    amostra = list(range(0, len(datas), max(1, (len(datas) + 4) // 5)))
    rotulos_eixo = [f"{datas.iloc[i]:%d/%m/%y}" if escala == "Semana" else rotulos[i] for i in amostra]
    fig.update_xaxes(tickvals=datas.iloc[amostra], ticktext=rotulos_eixo, tickangle=0 if len(amostra) < 4 else -30)
    fig.update_yaxes(tickprefix="R$ " if moeda else "", rangemode="tozero")
    if not moeda:
        fig.update_yaxes(dtick=max(1, int(serie[campo].max() // 5)))
    grafico(fig)
    st.caption("As lacunas indicam períodos sem vendas encontradas na amostra.")


def barras(nomes, valores, exibicao, unidade, altura=285, detalhes=None):
    detalhes = nomes if detalhes is None else detalhes
    fig = go.Figure(go.Bar(
        x=valores, y=nomes, orientation="h", marker_color=VERDE, text=exibicao,
        customdata=detalhes, textposition="auto", cliponaxis=False,
        hovertemplate="%{customdata}<br><b>%{text}</b><extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(title_text=unidade, rangemode="tozero")
    grafico(fig, altura)


def exportar_csv(tabela, rotulo, arquivo):
    st.download_button(
        rotulo, tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name=arquivo, mime="text/csv",
    )


def tabela_estoque(posicao, resumida=False):
    colunas = {
        "id_material": "Código", "categoria": "Material", "situacao": "Situação",
        "estoque_atual": "Saldo", "ponto_reposicao": "Mínimo",
    }
    if not resumida:
        colunas.update({"faltam": "Falta para o mínimo", "valor_rs": "Valor no estoque (R$)"})
    colunas["data"] = "Data do saldo"
    tabela = posicao[list(colunas)].rename(columns=colunas)
    exibicao = tabela.assign(**{"Data do saldo": tabela["Data do saldo"].dt.strftime("%d/%m/%Y")})
    exibicao["Situação"] = exibicao["Situação"].replace(
        {"Conferir dados": "Conferir dados"}
    )
    for coluna in ("Saldo", "Mínimo", "Falta para o mínimo"):
        if coluna in exibicao:
            exibicao[coluna] = exibicao[coluna].map(quantidade)
    if "Valor no estoque (R$)" in exibicao:
        exibicao["Valor no estoque (R$)"] = exibicao["Valor no estoque (R$)"].map(brl)
    st.dataframe(exibicao, hide_index=True, width="stretch")
    return tabela.assign(**{"Data do saldo": tabela["Data do saldo"].dt.strftime("%d/%m/%Y")})


def alertas(posicao):
    return posicao.loc[posicao["baixo"] | posicao["esgotado"] | posicao["atencao"]]


def visao_geral():
    cabecalho("Visão Geral", "Acompanhe o faturamento e veja quais materiais precisam de atenção.")
    with st.container(key="filtros-pareados"):
        vendas_col, estoque_col = st.columns(2)
        with vendas_col:
            vendas, periodo, escala, _ = recorte_vendas()
        with estoque_col:
            _, estoque, _, _ = recorte_estoque()
    resumo = vendas_resumo(vendas) if vendas is not None else None
    urgentes = alertas(estoque) if estoque is not None else None
    sem_saldo = estoque is not None and estoque.empty
    indicadores(
        ("Faturamento", brl(resumo["faturamento"] if resumo else None), "Vendas válidas no período"),
        ("Total de vendas", quantidade(resumo["total_vendas"] if resumo else None), "Transações únicas"),
        ("Ticket médio", brl(resumo["ticket_medio"] if resumo else None), "Valor registrado por venda"),
        ("Materiais em alerta", quantidade(len(urgentes) if urgentes is not None and not sem_saldo else None),
         "Esgotados ou no/abaixo do mínimo"),
    )
    if vendas is not None:
        st.subheader("Evolução do faturamento")
        evolucao(vendas, periodo, escala, "faturamento")
    st.subheader("Resumo das vendas")
    if vendas is not None and not vendas.empty:
        st.write(
            f"Foram registrados **{quantidade(len(vendas))} itens** em "
            f"**{quantidade(vendas['categoria_produto'].nunique())} tipos de peça** no período."
        )
    else:
        st.write("Nenhuma venda para resumir no período selecionado.")
    st.page_link(PAGINAS[VENDAS], label="Abrir análise de vendas")
    st.subheader("Alertas de estoque")
    if urgentes is not None and not urgentes.empty:
        tabela_estoque(urgentes.head(5), resumida=True)
        if len(urgentes) > 5:
            st.caption("Exibição dos cinco alertas de maior prioridade.")
        st.write("Confira o saldo físico desses materiais antes de preparar a próxima compra.")
    elif estoque is None or estoque.empty:
        st.info("Sem posição de estoque disponível para esta seleção.")
    elif estoque["situacao"].eq("Conferir dados").any():
        st.info("Entre os saldos avaliados, nenhum alerta. Alguns materiais ainda precisam de conferência.")
    else:
        st.write("Todos os materiais avaliados têm saldo positivo e atingem o mínimo.")
    st.page_link(PAGINAS[ESTOQUE], label="Abrir gestão de estoque")


def analise_vendas():
    cabecalho(VENDAS, "Veja o desempenho do período e compare os produtos registrados.")
    vendas, periodo, escala, _ = recorte_vendas(detalhado=True)
    if vendas is None:
        return

    resumo = vendas_resumo(vendas)
    indicadores(
        ("Faturamento", brl(resumo["faturamento"]), "Soma das vendas válidas"),
        ("Total de vendas", quantidade(resumo["total_vendas"]), "Cada venda conta uma vez"),
        ("Ticket médio", brl(resumo["ticket_medio"]), "Faturamento por venda"),
        ("Itens registrados", quantidade(len(vendas)), "Registros válidos, não unidades"),
    )
    st.subheader("Evolução das vendas")
    evolucao(vendas, periodo, escala, "vendas")
    if vendas.empty:
        return

    for coluna, titulo in [("categoria_produto", "Faturamento por tipo de peça"), ("forma_pagamento", "Faturamento por forma de pagamento")]:
        st.subheader(titulo)
        totais = vendas.groupby(coluna)["valor_rs"].sum().sort_values(ascending=False)
        barras(totais.index.map(escape), totais, totais.map(brl), "Faturamento (R$)")

    ranking, campo = ranking_produtos(vendas)
    st.subheader("Ranking de produtos")
    if ranking.empty:
        st.info("Os itens deste recorte estão sem código de produto.")
    else:
        unidade = "Unidades vendidas" if campo == "quantidade" else "Registros de itens"
        st.caption(
            "Como faltam quantidades vendidas, a comparação usa registros por código de produto."
            if campo == "registros" else "Produtos ordenados pela soma das quantidades vendidas."
        )
        top = ranking.head(8)
        nomes = top["categoria"].map(escape) + "<br>" + top["id_produto"].map(escape)
        barras(nomes, top[campo], top[campo].map(quantidade), unidade,
               altura=max(220, 32 * len(top) + 90),
               detalhes=top["categoria"].map(escape) + " · " + top["id_produto"].map(escape))
        if len(ranking) > len(top):
            st.caption(f"Os {len(top)} primeiros aparecem no gráfico. A tabela reúne todos os produtos identificados.")

    st.subheader("Detalhes de vendas")
    sem_codigo = int(vendas["id_produto"].isna().sum())
    if sem_codigo:
        st.caption(f"{quantidade(sem_codigo)} registros sem código de produto entram apenas nos totais.")
    if not ranking.empty:
        nomes = {"id_produto": "Código", "categoria": "Tipo de peça", "faturamento": "Faturamento (R$)"}
        nomes[campo] = unidade
        tabela = ranking[list(nomes)].rename(columns=nomes)
        exibicao = tabela.assign(**{unidade: tabela[unidade].map(quantidade),
                                   "Faturamento (R$)": tabela["Faturamento (R$)"].map(brl)})
        st.dataframe(exibicao, hide_index=True, width="stretch", height=330)
        exportar_csv(tabela, "Baixar resumo de vendas (CSV)", "resumo_vendas.csv")

    st.subheader("Leitura dos resultados")
    if not ranking.empty:
        lider = ranking.iloc[0]
        empatados = int(ranking[campo].eq(lider[campo]).sum())
        medida = "unidades vendidas" if campo == "quantidade" else "registros de itens"
        if empatados == 1:
            st.write(f"**{lider['categoria']} ({lider['id_produto']})** lidera com "
                     f"**{quantidade(lider[campo])} {medida}**.")
        else:
            st.write(f"**{quantidade(empatados)} produtos** dividem a liderança, "
                     f"com **{quantidade(lider[campo])} {medida}** cada.")
    if resumo["lucro_bruto"] is None:
        st.caption("O lucro bruto depende do custo de todos os itens vendidos no recorte.")
    else:
        st.write(f"**Lucro bruto registrado:** {brl(resumo['lucro_bruto'])}.")


def curva_material(historico, indice, ate):
    serie = historico.loc[
        historico["id_material"].eq(indice) & historico["data"].dt.normalize().le(pd.Timestamp(ate))
    ]
    fig = go.Figure()
    for campo, rotulo, cor, traco in (
        ("estoque_atual", "Saldo", VERDE, "solid"),
        ("ponto_reposicao", "Mínimo", "#705e43", "dash"),
    ):
        fig.add_scatter(
            x=serie["data"], y=serie[campo], name=rotulo, mode="lines+markers",
            line=dict(color=cor, width=2, dash=traco), marker=dict(size=4),
            customdata=serie["data"].dt.strftime("%d/%m/%Y"),
            hovertemplate="%{customdata}<br>" + rotulo + ": %{y}<extra></extra>",
        )
    fig.update_yaxes(rangemode="tozero", title_text="Quantidade")
    datas = serie["data"].iloc[::max(1, (len(serie) + 4) // 5)]
    fig.update_xaxes(tickvals=datas, ticktext=datas.dt.strftime("%d/%m/%y"), tickangle=-30)
    grafico(fig, legend=dict(orientation="h", y=1.02))
    st.caption("O gráfico mostra os registros disponíveis para o material até a data escolhida.")


def gestao_estoque():
    cabecalho(ESTOQUE, "Consulte o último saldo registrado e organize a reposição dos materiais.")
    historico, posicao, ate, material = recorte_estoque(detalhado=True)
    if posicao is None:
        return

    valor = soma_completa(posicao["valor_rs"])
    indicadores(
        ("Materiais cadastrados", quantidade(len(posicao)), "Códigos na seleção"),
        ("Valor do estoque", brl(valor), "A preços do registro" if valor is not None else "Saldo ou custo indisponível"),
        ("Para reposição", quantidade(len(alertas(posicao))), "No mínimo, abaixo ou esgotado"),
        ("Esgotados", quantidade(posicao["esgotado"].sum()), "Saldo igual a zero"),
    )
    if posicao.empty:
        st.info("Nenhum material encontrado para a data e as categorias escolhidas.")
        return
    st.subheader("Prioridade de reposição")
    st.caption("A lista começa pelos esgotados e segue com os saldos abaixo do mínimo, "
               "pela maior falta registrada, incluindo atenção no limite. As linhas usam a data mais recente de cada material.")
    if (posicao["baixo"] & posicao["esgotado"]).any():
        st.caption("Um material esgotado também conta como estoque baixo quando seu mínimo é maior que zero.")
    tabela = tabela_estoque(posicao)
    exportar_csv(tabela, "Baixar posição de estoque (CSV)", "posicao_estoque.csv")
    if material:
        st.subheader("Histórico do saldo")
        curva_material(historico, material, ate)
    st.subheader("O que fazer agora")
    urgentes = alertas(posicao)
    if not urgentes.empty:
        primeiro = urgentes.iloc[0]
        st.write(f"Comece conferindo o saldo de **{primeiro['categoria']} ({primeiro['id_material']})**. "
                 "Use a coluna de falta para saber quanto precisa para chegar ao mínimo registrado.")
    else:
        st.write("Nenhum saldo conhecido pede reposição nesta seleção.")
    if posicao["situacao"].eq("Conferir dados").any():
        st.write("Complete o saldo e o mínimo dos materiais marcados como **Conferir dados**.")


def insights():
    cabecalho(INSIGHTS, "Use os registros disponíveis para decidir o que conferir e o que acompanhar.")
    with st.container(key="filtros-pareados"):
        vendas_col, estoque_col = st.columns(2)
        with vendas_col:
            vendas, _, _, qualidade = recorte_vendas()
        with estoque_col:
            _, posicao, _, _ = recorte_estoque()
    if vendas is not None and not vendas.empty and vendas["valor_rs"].sum() > 0:
        por_tipo = vendas.groupby("categoria_produto")["valor_rs"].sum().sort_values(ascending=False)
        participacao = por_tipo.div(por_tipo.sum()).mul(100)
        indicadores(
            ("Maior participação", numero(participacao.iloc[0], 1) + "%", participacao.index[0]),
            ("Tipos de peça no recorte", quantidade(len(por_tipo)), "Com registros de venda"),
        )
        st.subheader("Participação no faturamento por tipo de peça")
        top = participacao.head(6)
        barras(top.index.map(escape), top, top.map(lambda valor: numero(valor, 1) + "%"), "Participação (%)")
        if len(participacao) > len(top):
            st.caption(f"Os {len(top)} tipos com maior participação aparecem no gráfico.")
        st.caption("A participação usa o faturamento de todos os tipos na seleção.")
    else:
        participacao = None

    st.subheader("Problemas identificados")
    if posicao is not None and not posicao.empty:
        urgentes = alertas(posicao)
        if not urgentes.empty:
            ids = ", ".join(urgentes["id_material"].head(5))
            st.write(f"**{quantidade(len(urgentes))} materiais pedem conferência de reposição.** "
                     f"Comece por {ids}.")
        else:
            st.write("Os saldos avaliados estão sem alertas de reposição na data selecionada.")
        if soma_completa(posicao["valor_rs"]) is None:
            st.write("**Valor do estoque pendente.** Alguns materiais precisam de saldo ou custo unitário.")
        if posicao["situacao"].eq("Conferir dados").any():
            st.write("**Reposição pendente de avaliação.** Alguns materiais estão sem saldo ou mínimo confiável.")
    if qualidade:
        avisos = []
        for campo, rotulo in (
            ("incompletas", "transações marcadas como incompletas"),
            ("outras_excluidas", "transações com dados inválidos ou conflitantes"),
            ("sem_codigo", "linhas sem código de venda"),
            ("linhas_repetidas", "linhas repetidas"),
        ):
            if qualidade[campo]:
                avisos.append(f"{quantidade(qualidade[campo])} {rotulo}")
        if avisos:
            st.write("**Registros excluídos na planilha inteira.** " + ", ".join(avisos) + ".")
    if vendas is not None and not vendas.empty and vendas["quantidade"].isna().any():
        st.write("**Quantidade vendida incompleta.** O ranking disponível usa os registros de itens.")
    if vendas is not None and not vendas.empty and vendas["custo_item"].isna().any():
        st.write("**Lucro bruto indisponível.** Faltam custos de produção das peças vendidas.")

    st.subheader("Oportunidades de melhoria")
    if participacao is not None:
        st.write(f"**{participacao.index[0]}** teve a maior participação no faturamento do recorte. "
                 "Compare com vendas recentes para decidir se vale manter o destaque desse tipo de peça.")
    else:
        st.write("Selecione um período com faturamento registrado para comparar os tipos de peça.")

    st.subheader("Próximos passos")
    acoes = []
    if posicao is not None and not alertas(posicao).empty:
        acoes.append("Confira as quantidades físicas na lista de reposição antes de comprar.")
    if vendas is not None and (vendas["quantidade"].isna() | vendas["custo_item"].isna()).any():
        acoes.append("Registre a quantidade e o custo de produção por item nas próximas vendas.")
    if not acoes:
        acoes.append("Confira se as planilhas refletem as vendas e os saldos mais recentes do ateliê.")
    st.markdown("\n".join(f"- {acao}" for acao in acoes))
    with st.expander("Como interpretar as bases históricas"):
        st.write("Vendas e estoque cobrem períodos distintos. Confira registros atuais para decidir "
                 "sobre compras e produção.")
        st.write("A planilha de vendas é uma amostra. O ticket médio considera os valores dos itens "
                 "disponíveis por transação. Os rótulos de produtos foram adaptados no projeto.")
        st.write("O valor do estoque multiplica saldo e custo unitário registrados, material por material.")


def main():
    st.set_page_config(page_title="Arte e Criatividade", page_icon=":material/storefront:", layout="wide")
    st.html(Path(__file__).with_name("estilo.css"))

    paginas = [
        st.Page(visao_geral, title="Visão Geral", default=True),
        st.Page(analise_vendas, title=VENDAS, url_path="vendas"),
        st.Page(gestao_estoque, title=ESTOQUE, url_path="estoque"),
        st.Page(insights, title=INSIGHTS, url_path="insights"),
    ]
    PAGINAS.update({pagina.title: pagina for pagina in paginas})
    selecionada = st.navigation(paginas, position="hidden")
    with st.sidebar:
        st.html('<div class="marca">Arte e<br>Criatividade</div>')
        for pagina in paginas:
            st.page_link(pagina)
        st.caption("Vendas e estoque históricos")
    selecionada.run()


PAGINAS = {}

if __name__ == "__main__":
    main()
