import unittest
from unittest.mock import patch
import pandas as pd
from pipeline.carregamento import carregar_remoto, ARQUIVO_VENDAS, ARQUIVO_ESTOQUE
from services.indicadores import vendas_resumo, ultimo_estoque

class TestPipeline(unittest.TestCase):
    def test_remoto_vendas(self):
        with patch('pipeline.carregamento.ler_csv_remoto', return_value=pd.read_excel(ARQUIVO_VENDAS, sheet_name='Vendas')) as ler:
            vendas, _ = carregar_remoto('vendas')
            ler.assert_called_once_with('vendas_organizadas.csv')
            self.assertAlmostEqual(vendas_resumo(vendas)['faturamento'], 34679.05)
    def test_remoto_estoque(self):
        with patch('pipeline.carregamento.ler_csv_remoto', return_value=pd.read_excel(ARQUIVO_ESTOQUE)):
            h = carregar_remoto('estoque')
            self.assertIn('unidades_usadas', h)
            p = ultimo_estoque(h, h.data.max())
            self.assertEqual(len(p), 20)
            self.assertAlmostEqual(p.valor_rs.sum(), 248801.94)
    def test_falha_remota(self):
        with patch('pipeline.carregamento.ler_csv_remoto', side_effect=OSError('offline')):
            with self.assertRaises(OSError): carregar_remoto('vendas')
    def test_igualdade(self):
        h = pd.DataFrame({'id_material':['A'], 'data':[pd.Timestamp('2024-01-01')], 'estoque_atual':[5], 'ponto_reposicao':[5], 'preco_unitario_rs':[2]})
        p = ultimo_estoque(h, h.data.max())
        self.assertEqual(p.situacao.iloc[0], 'Atenção')
        self.assertTrue(p.atencao.iloc[0])
