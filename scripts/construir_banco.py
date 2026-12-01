"""Monta o banco SQLite a partir dos arquivos brutos, roda a limpeza e as views,
e confere os resultados com o gabarito.

Rodar: python scripts/construir_banco.py
"""

import csv
import sqlite3
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
GABARITO = RAIZ / "dados" / "gabarito"
SQL = RAIZ / "sql"
BANCO = RAIZ / "banco" / "cartoes.db"

# Tabela de origem (stg_*) -> arquivo bruto
CARGAS = {
    "stg_lojas": BRUTOS / "lojas.csv",
    "stg_cartoes": BRUTOS / "cartoes.csv",
    "stg_fornecedores_de_para": BRUTOS / "fornecedores_de_para.csv",
    "stg_transacoes": BRUTOS / "transacoes.csv",
    "stg_recargas": BRUTOS / "recargas.csv",
}


def upper_pt(texto):
    """Maiúsculas com acento, que o UPPER do SQLite não faz."""
    return texto.upper() if isinstance(texto, str) else texto


def carregar(conn, tabela, arquivo):
    """Carrega o CSV bruto como texto, sem nenhuma limpeza."""
    with open(arquivo, encoding="utf-8", newline="") as f:
        leitor = csv.reader(f, delimiter=";")
        cabecalho = next(leitor)
        colunas = ", ".join(f'"{c}" TEXT' for c in cabecalho)
        conn.execute(f"DROP TABLE IF EXISTS {tabela}")
        conn.execute(f"CREATE TABLE {tabela} ({colunas})")
        marcas = ",".join("?" * len(cabecalho))
        conn.executemany(f"INSERT INTO {tabela} VALUES ({marcas})", leitor)


def conferir(conn):
    """Compara o banco com o gabarito. Devolve a quantidade de divergências."""
    erros = 0

    with open(GABARITO / "consumo_mensal.csv", encoding="utf-8") as f:
        esperado = {(r["loja"], int(r["ano"]), int(r["mes"])): float(r["valor"])
                    for r in csv.DictReader(f, delimiter=";")}
    obtido = {(l, a, m): v for l, a, m, v in conn.execute(
        "SELECT loja, ano, mes, valor FROM vw_consumo_mensal")}
    for chave in sorted(set(esperado) | set(obtido)):
        if abs(esperado.get(chave, 0.0) - obtido.get(chave, 0.0)) > 0.01:
            erros += 1
            print(f"  divergência consumo {chave}: gabarito={esperado.get(chave)} banco={obtido.get(chave)}")

    with open(GABARITO / "resumo_2026.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            linha = conn.execute(
                "SELECT consumido_2026, creditado_2026, pendentes_qtd_2026 FROM vw_resumo_loja WHERE loja = ?",
                (r["loja"],)).fetchone()
            if linha is None:
                erros += 1
                print(f"  loja {r['loja']} não encontrada no banco")
                continue
            consumido, creditado, pendentes = linha
            if abs(float(r["consumido_2026"]) - consumido) > 0.01:
                erros += 1
                print(f"  divergência consumido 2026 {r['loja']}: {r['consumido_2026']} x {consumido}")
            if abs(float(r["creditado_2026"]) - creditado) > 0.01:
                erros += 1
                print(f"  divergência creditado 2026 {r['loja']}: {r['creditado_2026']} x {creditado}")
            if int(r["pendentes_qtd_2026"]) != pendentes:
                erros += 1
                print(f"  divergência pendentes {r['loja']}: {r['pendentes_qtd_2026']} x {pendentes}")
    return erros


def main():
    BANCO.parent.mkdir(parents=True, exist_ok=True)
    if BANCO.exists():
        BANCO.unlink()
    conn = sqlite3.connect(BANCO)
    conn.create_function("UPPER_PT", 1, upper_pt)

    for tabela, arquivo in CARGAS.items():
        carregar(conn, tabela, arquivo)
    conn.commit()

    for script in ["01_limpeza.sql", "02_views.sql"]:
        conn.executescript((SQL / script).read_text(encoding="utf-8"))

    print("Qualidade dos dados:")
    for etapa, linhas in conn.execute("SELECT etapa, linhas FROM log_limpeza"):
        print(f"  {etapa}: {linhas}")

    erros = conferir(conn)
    conn.close()
    if erros:
        print(f"\nFALHOU: {erros} divergência(s) com o gabarito.")
        sys.exit(1)
    print("\nOK: a limpeza bate com o gabarito (consumo mensal e resumo 2026).")


if __name__ == "__main__":
    main()
