def _validar_colunas(df, obrigatorias):
    ausentes = sorted(set(obrigatorias) - set(df.columns))
    if ausentes:
        raise ValueError("Faltam colunas na planilha: " + ", ".join(ausentes))


