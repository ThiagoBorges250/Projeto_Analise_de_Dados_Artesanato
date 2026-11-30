# Arte e Criatividade — Análise Inteligente de Dados

Projeto de Atividade Curricular de Extensão (ACE) voltado à análise de vendas e estoque de materiais artesanais, desenvolvido para apoiar a gestão da empresa Arte e Criatividade.

**[Acessar o painel interativo no Streamlit](https://painel-arte-e-criatividade.streamlit.app/)** · [Repositório GitHub](https://github.com/ThiagoBorges250/Projeto_Analise_de_Dados_Artesanato)

## 1. Identificação acadêmica

| Informação | Descrição |
|---|---|
| Instituição | Centro Universitário Santo Agostinho — UNIFSA |
| Curso | Bacharelado em Engenharia de Software — 4º período |
| Semestre | 2026.2 |
| Atividade | Análise Inteligente de Dados |
| Professora | Ma. Heloisa Guimarães Coelho |
| Linha de extensão | Tecnologia e Inovação aplicada à comunidade |
| Período previsto | 22/09/2026 a 04/12/2026 |
| Carga horária | 36 horas |
| Local | Teresina — PI |
| Público atendido | Uma empreendedora do setor artesanal |

### Integrantes

- Bilsã Ferreira de Carvalho Júnior
- Geovanny Mahtus Aguiar Silva
- Guilherme Edilson de Almeida Cavalcante
- Ismael de Sousa Sales
- Kessedy Rodrigues de Araújo
- Thiago Borges Menezes Silva

## 2. Contexto e objetivo

A empresa apresentava dificuldades na organização dos registros de vendas e materiais. Parte das informações não era registrada formalmente, dificultando a consulta e o planejamento de reposições.

O objetivo do projeto é organizar os dados disponíveis e disponibilizar indicadores e visualizações que apoiem a tomada de decisões da empreendedora. O painel é uma ferramenta analítica, não um sistema de registro de vendas em tempo real.

## 3. Atividades desenvolvidas

1. Levantamento de informações junto à empreendedora.
2. Reuniões para análise das necessidades e definição da solução.
3. Limpeza, tratamento e organização das bases.
4. Análise exploratória de vendas e estoque.
5. Desenvolvimento e publicação de um painel interativo.

## 4. Metodologia técnica

O fluxo de dados segue as etapas de extração, transformação, validação e disponibilização dos indicadores:

```mermaid
flowchart LR
    A[Planilhas e CSVs] --> B[Extração]
    B --> C[Transformação e validação]
    C --> D[Indicadores]
    D --> E[Painel Streamlit]
    C --> F[Notebooks de análise]
```

- **Extração:** leitura dos arquivos CSV versionados no GitHub, com contingência local no painel.
- **Transformação:** padronização de textos, datas e valores numéricos; identificação de duplicidades e exclusão de transações incompletas ou inválidas.
- **Análise exploratória:** investigação de padrões temporais, categorias, pagamentos, preços e histórico de estoque.
- **Indicadores:** funções compartilhadas no módulo `services/indicadores.py`.
- **Visualização:** gráficos, tabelas, filtros e exportação de resultados pelo Streamlit.

## 5. Bases de dados e limitações

| Base | Período observado | Registros originais |
|---|---|---:|
| `vendas_organizadas.csv` | 04/10/2016 a 29/08/2018 | 418 |
| `estoque_materiais.csv` | 01/01/2022 a 01/01/2024 | 2.940 |

A base reduzida não comprova cobertura integral dos períodos. Ausência de registros não significa ausência de vendas. As bases de vendas e estoque abrangem períodos distintos e não permitem cruzamento temporal direto. Os indicadores representam os registros disponíveis, não necessariamente toda a atividade da empresa.

## 6. Funcionalidades do painel

### Vendas

- Faturamento registrado, número de vendas distintas e ticket médio.
- Evolução temporal e análise por categoria e forma de pagamento.
- Ranking de produtos e filtros de consulta.

### Estoque

- Consulta ao último saldo registrado por material na data selecionada.
- Identificação de materiais críticos, esgotados ou em atenção.
- Valor estimado do estoque com base nos saldos e preços registrados.
- Histórico de saldo por material e exportação da posição de estoque.

## 7. Resultados de referência

Na análise da base publicada, foram identificados:

| Indicador de vendas | Resultado |
|---|---:|
| Faturamento registrado | R$ 34.679,05 |
| Vendas válidas | 349 |
| Ticket médio | R$ 99,37 |
| Itens registrados válidos | 417 |
| Vendas incompletas excluídas | 1 |

O faturamento corresponde à soma dos valores registrados. O ticket médio é calculado dividindo esse valor pelo número de vendas distintas. Itens registrados não equivalem a unidades vendidas; a base não permite calcular lucro sem informações suficientes de custos.

## 8. Tecnologias utilizadas

Python, Pandas, Streamlit, Plotly, Matplotlib, Seaborn, Jupyter Notebook, Git e GitHub.

## 9. Estrutura do projeto

```text
Projeto_Analise_de_Dados_Artesanato/
├── app.py
├── analise.py
├── estilo.css
├── requirements.txt
├── README.md
├── vendas_organizadas.csv
├── estoque_materiais.csv
├── tratamento_vendas.ipynb
├── tratamento_estoque.ipynb
├── dados/
├── pipeline/
│   ├── extracao.py
│   ├── transformacao.py
│   ├── validacao.py
│   └── carregamento.py
├── services/
│   └── indicadores.py
├── test_analise.py
└── test_pipeline.py
```

## 10. Como executar no VS Code

Clone o repositório e abra sua pasta no VS Code:

```powershell
git clone https://github.com/ThiagoBorges250/Projeto_Analise_de_Dados_Artesanato.git
cd Projeto_Analise_de_Dados_Artesanato
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

O endereço local padrão é `http://localhost:8501`.

Para executar os testes:

```powershell
.venv\Scripts\python.exe -m unittest discover -v
```

Os notebooks podem ser abertos no VS Code ou Google Colab. Para reproduzir os resultados, execute todas as células utilizando a versão correspondente dos dados e do pipeline.

## 11. Avaliação acadêmica e social

O projeto integrou teoria e prática ao aplicar conhecimentos de ciência de dados, construção de indicadores e visualização de informações a uma demanda real. A experiência contribuiu para o desenvolvimento de competências técnicas, comunicação com clientes e trabalho em equipe.

As principais dificuldades relatadas foram o alinhamento com alunos de outros períodos e a construção das bases diante da ausência de registros formais de parte das informações.

Como resultado, foi disponibilizado um painel que permite consultar o histórico de vendas, acompanhar indicadores e identificar necessidades de reposição de materiais. Não foi realizada uma mensuração quantitativa do impacto financeiro da solução.

## 12. Relatório acadêmico e evidências

O relatório de ACE complementa esta documentação técnica com a identificação institucional, atividades desenvolvidas, avaliação e registros de evidências. Mantenha o relatório final aprovado junto à documentação do projeto, observando a autorização para divulgação de informações pessoais e imagens antes de publicar arquivos em um repositório público.

---

Projeto acadêmico de extensão — Engenharia de Software | UNIFSA | 2026.2
