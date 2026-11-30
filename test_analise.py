import unittest
from datetime import date

import pandas as pd

from analise import (
    carregar_estoque,
    carregar_vendas,
    filtrar_vendas,
    preparar_estoque,
    preparar_vendas,
    ranking_produtos,
    soma_completa,
    ultimo_estoque,
    vendas_por_periodo,
    vendas_resumo,
)


class TesteVendas(unittest.TestCase):
    def test_indicadores_da_planilha(self):
        vendas, qualidade = carregar_vendas()
        resumo = vendas_resumo(vendas)
        self.assertEqual(qualidade["incompletas"], 1)
        self.assertEqual(resumo["total_vendas"], 349)
        self.assertAlmostEqual(resumo["faturamento"], 34679.05)
        self.assertAlmostEqual(resumo["ticket_medio"], 34679.05 / 349)
        self.assertIsNone(resumo["quantidade"])
        self.assertIsNone(resumo["lucro_bruto"])
        ranking, campo = ranking_produtos(vendas)
        self.assertEqual(campo, "registros")
        self.assertEqual(ranking.iloc[0]["id_produto"], "PROD-01815")
        self.assertEqual(ranking[campo].sum(), len(vendas))

    def test_transacao_incompleta_conflito_e_duplicata(self):
        bruto = pd.DataFrame(
            [
                ("V1", 1, "P1", "2024-01-01", 20, "não", 2, 3),
                ("V1", 1, "P1", "2024-01-01", 20, "não", 2, 3),
                ("V1", 2, "P2", "2024-01-01", 15, "nao", 3, 2),
                ("V2", 1, "P2", "2024-01-01", 50, "nao", 1, 30),
                ("V2", 2, "P1", "2024-01-01", 35, "sim", 1, 20),
                ("V3", 1, "P1", "2024-01-01", 99, "nao", 1, 4),
                ("V3", 1, "P1", "2024-01-01", 90, "nao", 1, 4),
            ],
            columns=["id_venda", "item", "id_produto", "data_venda", "valor_rs", "venda_incompleta",
                     "quantidade", "custo_unitario_rs"],
        )
        vendas, qualidade = preparar_vendas(bruto)
        self.assertEqual(qualidade["linhas_repetidas"], 1)
        self.assertEqual(qualidade["outras_excluidas"], 1)
        self.assertEqual(vendas_resumo(vendas), {
            "faturamento": 35, "total_vendas": 1, "ticket_medio": 35,
            "quantidade": 5, "lucro_bruto": 23,
        })
        ranking, campo = ranking_produtos(vendas)
        self.assertEqual(campo, "quantidade")
        self.assertEqual(ranking["id_produto"].to_list(), ["P2", "P1"])

    def test_periodo_vazio_lacunas_e_filtros(self):
        vendas, _ = carregar_vendas()
        dias = date(2016, 10, 4), date(2016, 10, 4)
        dado = filtrar_vendas(vendas, dias, ["Panela de barro"], ["Dinheiro"])
        self.assertEqual(len(dado), 1)
        self.assertAlmostEqual(vendas_resumo(dado)["faturamento"], 89.9)
        vazio = filtrar_vendas(vendas, dias, ["Panela de barro"], ["Pix"])
        self.assertIsNone(vendas_resumo(vazio)["ticket_medio"])
        periodo = date(2016, 10, 1), date(2017, 1, 31)
        serie = vendas_por_periodo(filtrar_vendas(vendas, periodo), periodo, "Mês")
        self.assertEqual(serie["vendas"].isna().to_list(), [False, True, True, False])


class TesteEstoque(unittest.TestCase):
    def test_indicadores_da_planilha(self):
        historico = carregar_estoque()
        ultima_data = date(2024, 1, 1)
        posicao = ultimo_estoque(historico, ultima_data)
        self.assertEqual(len(posicao), 20)
        self.assertEqual(posicao["baixo"].sum(), 2)
        self.assertEqual(posicao["esgotado"].sum(), 0)
        self.assertAlmostEqual(soma_completa(posicao["valor_rs"]), 248801.94)
        self.assertEqual(posicao["id_material"].head(2).to_list(), ["MAT-0003", "MAT-0016"])
        self.assertEqual(len(ultimo_estoque(historico, ultima_data, ["Argila"])), 4)

    def test_data_corte_igualdade_zero_custo_ausente_e_conflito(self):
        bruto = pd.DataFrame(
            [
                ("A", "2024-01-01", "Gesso", 4, 4, 2),
                ("A", "2024-01-03", "Argila", 20, 4, 2),
                ("B", "2024-01-02", "Argila", 0, 4, None),
                ("C", "2024-01-02", "Argila", 3, 8, None),
                ("D", "2024-01-02", "Argila", 12, 8, 2),
                ("D", "2024-01-02", "Argila", 15, 8, 2),
            ],
            columns=["id_material", "data", "categoria", "estoque_atual", "ponto_reposicao", "preco_unitario_rs"],
        )
        historico = preparar_estoque(bruto)
        posicao = ultimo_estoque(historico, date(2024, 1, 2)).set_index("id_material")
        self.assertEqual(posicao.index.to_list(), ["B", "C", "D", "A"])
        self.assertEqual(posicao.loc["A", "estoque_atual"], 4)
        self.assertFalse(posicao.loc["A", "baixo"])
        self.assertTrue(posicao.loc["B", "esgotado"])
        self.assertTrue(posicao.loc["B", "baixo"])
        self.assertEqual(posicao.loc["B", "valor_rs"], 0)
        self.assertEqual(posicao.loc["C", "faltam"], 5)
        self.assertTrue(pd.isna(posicao.loc["D", "estoque_atual"]))
        self.assertIsNone(soma_completa(posicao["valor_rs"]))
        self.assertTrue(ultimo_estoque(historico, date(2024, 1, 4), ["Gesso"]).empty)


if __name__ == "__main__":
    unittest.main()
