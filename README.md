# Projeto_Analise_de_Dados_Artesanato

[Abrir o painel Arte e Criatividade no Streamlit](https://painel-arte-e-criatividade.streamlit.app/)

## Objetivo

Projeto de extensão Arte e Criatividade: apoiar a análise de vendas e estoque de materiais por meio de um painel gerencial interativo.

## Metodologia

1. Extração dos CSVs versionados no GitHub, com contingência local no painel.
2. Transformação e validação pelo módulo `pipeline/`: padronização, duplicidades, datas e valores inválidos, exclusão de transações incompletas e organização do histórico de estoque.
3. Indicadores compartilhados em `services/indicadores.py`: faturamento registrado, vendas distintas, ticket médio e itens registrados. Itens não equivalem a unidades; lucro e quantidade exigem dados suficientes.
4. Análise exploratória nos notebooks `tratamento_vendas.ipynb` e `tratamento_estoque.ipynb` e visualização no Streamlit.
5. Estoque: posição mais recente por material na data selecionada; valor calculado pelo saldo e preço unitário registrados.

## Cobertura e limitações

- Vendas: registros de 04/10/2016 a 29/08/2018; 418 linhas na base publicada, das quais 417 válidas, correspondentes a 349 vendas válidas na revisão de referência.
- Estoque: registros de 01/01/2022 a 01/01/2024. Os períodos são distintos e não permitem cruzamento temporal direto.
- A base reduzida não comprova cobertura integral dos períodos. Ausência de registros não significa ausência de vendas; os indicadores descrevem somente os dados disponíveis, não necessariamente o negócio inteiro.
- A origem e representatividade dos dados devem ser confirmadas com a equipe. Não se imputam preços nem quantidades.
- O notebook de vendas registra a revisão Git, hashes dos módulos utilizados e da base serializada para rastreabilidade. A exportação tratada não substitui os CSVs originais.

## Execução local

```bash
pip install -r requirements.txt
python -m unittest -v
python -m streamlit run app.py
```

Para reproduzir a análise de vendas, abra o notebook no Colab ou VS Code e execute todas as células (requer pandas, matplotlib e seaborn).

## Colaboração

Utilize branches separadas e Pull Requests para revisar alterações antes de integrar à main.
