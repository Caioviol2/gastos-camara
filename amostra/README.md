# Amostra (dados fictícios)

Os arquivos `Ano-2024.csv` e `Ano-2025.csv` desta pasta são **inventados**. Eles seguem o mesmo formato dos arquivos oficiais da Câmara, mas os nomes de deputados, partidos e fornecedores são fictícios.

Servem para duas coisas:

- **Testes automatizados:** o pipeline inteiro roda sobre eles em poucos segundos.
- **Desenvolvimento:** dá para mexer no dbt sem baixar dezenas de MB. Use `python -m pipeline executar --amostra`.

Para gerar de novo: `python amostra/gerar_amostra.py`.
