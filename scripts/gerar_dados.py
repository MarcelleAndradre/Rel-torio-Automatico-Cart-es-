"""Gera dados fictícios de cartões corporativos, com sujeira proposital para a limpeza em SQL.

Saídas:
  dados/brutos/     arquivos como chegam da operadora: formatos mistos, duplicados,
                    nomes de fornecedor escritos de vários jeitos, comprovantes em siglas
  dados/gabarito/   resultado correto, usado para conferir se a limpeza em SQL está certa

Rodar: python scripts/gerar_dados.py
"""

import csv
import random
from collections import defaultdict
from datetime import date
from pathlib import Path

SEMENTE = 2026
RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
GABARITO = RAIZ / "dados" / "gabarito"

LOJAS = [
    ("LJ01", "Loja Centro", "Manaus"),
    ("LJ02", "Loja Zona Norte", "Manaus"),
    ("LJ03", "Loja Zona Sul", "Manaus"),
    ("LJ04", "Loja Interior", "Itacoatiara"),
    ("LJ05", "Loja Online", "Manaus"),
]

PORTADORES = [
    "Ana Lima", "Bruno Souza", "Carla Mendes", "Diego Ferreira", "Elaine Rocha",
    "Felipe Gomes", "Gabriela Nunes", "Henrique Dias", "Isabela Costa", "Joel Araújo",
    "Karina Melo", "Lucas Teixeira", "Mariana Pires", "Nelson Barros", "Olívia Santos",
]

# fornecedor, categoria, peso de sorteio, faixa de valor (min, max)
FORNECEDORES = [
    ("Padaria Queiroz", "Alimentação", 3.0, (15, 160)),
    ("Mercado Queiroz", "Alimentação", 3.0, (80, 600)),
    ("Posto Santa Rita", "Combustível", 3.0, (150, 350)),
    ("Papelaria Central", "Escritório", 2.0, (40, 400)),
    ("Mercado Bom Preço", "Alimentação", 2.0, (60, 500)),
    ("Restaurante Sabor da Terra", "Alimentação", 2.0, (60, 300)),
    ("Ferragem Norte", "Manutenção", 1.5, (30, 700)),
    ("Farmácia Vida", "Saúde", 1.5, (20, 250)),
    ("Gráfica Rápida", "Escritório", 1.0, (50, 900)),
    ("Oficina Auto Center", "Manutenção", 1.0, (120, 900)),
    ("Transportadora Rápido Sul", "Transporte", 1.0, (90, 600)),
    ("Hotel Beira Rio", "Viagens", 0.5, (200, 800)),
    ("Companhia Aérea Azul Norte", "Viagens", 0.4, (400, 1500)),
    ("Software Office Cloud", "Serviços", 0.6, (80, 450)),
    ("Contabilidade Prime", "Serviços", 0.4, (300, 1200)),
]

# Fornecedor que não está no de-para de propósito: a limpeza precisa tratá-lo como "Sem categoria".
NAO_MAPEADO = ("Floricultura Jardim Verde", 0.3, (40, 220))

MESES = [(2025, m) for m in range(1, 13)] + [(2026, m) for m in range(1, 12)]


def variantes_digitadas(nome):
    """Formas como o mesmo fornecedor costuma aparecer no extrato da operadora."""
    primeira, _, resto = nome.partition(" ")
    abreviado = f"{primeira[:3]}. {resto}" if resto else nome
    return [nome, nome.lower(), nome.upper() + "  ", abreviado.upper()]


def formatar_valor(v, rng):
    """Mistura formatos: pt-BR, com R$, e número puro com ponto decimal."""
    sinal = "-" if v < 0 else ""
    absoluto = abs(v)
    sorteio = rng.random()
    if sorteio < 0.70:
        texto = f"{absoluto:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"{sinal}{texto}"
    if sorteio < 0.80:
        texto = f"{absoluto:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {sinal}{texto}"
    return f"{sinal}{absoluto:.2f}"


def formatar_data(d, rng):
    if rng.random() < 0.92:
        return d.strftime("%d/%m/%Y")
    return d.isoformat()


def formatar_comprovante(tem, rng):
    if tem:
        return rng.choice(["Sim", "Sim", "Sim", "S", "sim"])
    return rng.choice(["Não", "Nao", "N", ""])


def escrever(caminho, cabecalho, linhas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cabecalho)
        w.writerows(linhas)


def main():
    rng = random.Random(SEMENTE)

    # Cartões: três por loja, cada um com um portador.
    cartoes = []
    cartoes_por_loja = defaultdict(list)
    portadores = iter(PORTADORES * 3)
    for loja, _, _ in LOJAS:
        for n in range(1, 4):
            cartao = f"CT-{loja[-2:]}{n}"
            portador = next(portadores)
            final = f"{rng.randint(1000, 9999)}"
            cartoes.append((cartao, loja, portador, f"**** **** **** {final}"))
            cartoes_por_loja[loja].append(cartao)

    # Transações limpas (o que deveria chegar pronto).
    pesos = [f[2] for f in FORNECEDORES]
    limpas = []
    seq = 0
    for ano, mes in MESES:
        for loja, _, _ in LOJAS:
            for _ in range(rng.randint(10, 22)):
                seq += 1
                nome, categoria, _, (vmin, vmax) = rng.choices(FORNECEDORES, weights=pesos)[0]
                valor = round(rng.uniform(vmin, vmax), 2)
                if rng.random() < 0.015:  # estorno, valor negativo
                    valor = -round(valor * 0.5, 2)
                limpas.append({
                    "id": f"T{seq:06d}",
                    "cartao": rng.choice(cartoes_por_loja[loja]),
                    "loja": loja,
                    "data": date(ano, mes, rng.randint(1, 28)),
                    "fornecedor": nome,
                    "categoria": categoria,
                    "valor": valor,
                    "comprovante": rng.random() < 0.88,
                })
        # Fornecedor fora do de-para, com pouco peso.
        if rng.random() < 0.9:
            seq += 1
            nome, _, vfaixa = NAO_MAPEADO[0], NAO_MAPEADO[1], NAO_MAPEADO[2]
            loja = rng.choice([l for l, _, _ in LOJAS])
            limpas.append({
                "id": f"T{seq:06d}", "cartao": rng.choice(cartoes_por_loja[loja]), "loja": loja,
                "data": date(ano, mes, rng.randint(1, 28)), "fornecedor": nome,
                "categoria": "Sem categoria", "valor": round(rng.uniform(*vfaixa), 2),
                "comprovante": rng.random() < 0.9,
            })

    # Transações sujas (como chegam).
    brutas = []
    for t in limpas:
        loja_txt = t["loja"]
        if rng.random() < 0.03:
            loja_txt = rng.choice([loja_txt.lower(), f" {loja_txt} "])
        cartao_txt = t["cartao"] if rng.random() > 0.02 else f" {t['cartao']}"
        fornecedor_txt = t["fornecedor"]
        if t["categoria"] != "Sem categoria" and rng.random() < 0.35:
            fornecedor_txt = rng.choice(variantes_digitadas(t["fornecedor"]))
        if rng.random() < 0.02:
            fornecedor_txt = ""  # fornecedor não informado
        linha = [
            t["id"], cartao_txt, loja_txt, formatar_data(t["data"], rng),
            fornecedor_txt, formatar_valor(t["valor"], rng),
            formatar_comprovante(t["comprovante"], rng),
        ]
        brutas.append(linha)
        if rng.random() < 0.02:  # duplicado exato, como uma reexportação
            brutas.append(list(linha))

    rng.shuffle(brutas)

    # Recargas: crédito mensal de cada cartão, um pouco acima do consumo do mês.
    consumo_cartao_mes = defaultdict(float)
    for t in limpas:
        consumo_cartao_mes[(t["cartao"], t["data"].year, t["data"].month)] += t["valor"]
    recargas = []
    for cartao, ano, mes in sorted({(c[0], a, m) for c in cartoes for a, m in MESES}):
        consumo = consumo_cartao_mes.get((cartao, ano, mes), 0.0)
        credito = max(500, round(consumo * 1.1 / 50) * 50)
        data = date(ano, mes, 5)
        recargas.append([cartao, formatar_data(data, rng), formatar_valor(credito, rng)])

    # Referências limpas (sem sujeira).
    escrever(BRUTOS / "lojas.csv", ["codigo", "nome", "cidade"], LOJAS)
    escrever(BRUTOS / "cartoes.csv", ["cartao", "loja", "portador", "mascara"], cartoes)
    de_para = []
    vistos = set()
    for nome, categoria, _, _ in FORNECEDORES:
        for v in variantes_digitadas(nome):
            chave = v.strip().upper()
            if chave not in vistos:
                vistos.add(chave)
                de_para.append([chave, nome, categoria])
    escrever(BRUTOS / "fornecedores_de_para.csv", ["nome_bruto", "nome_canonico", "categoria"], de_para)
    escrever(BRUTOS / "transacoes.csv",
             ["id_transacao", "cartao", "loja", "data", "fornecedor", "valor", "comprovante"], brutas)
    escrever(BRUTOS / "recargas.csv", ["cartao", "data", "valor"], recargas)

    # Gabarito: o que a limpeza deve produzir.
    mensal = defaultdict(float)
    for t in limpas:
        mensal[(t["loja"], t["data"].year, t["data"].month)] += t["valor"]
    escrever(GABARITO / "consumo_mensal.csv", ["loja", "ano", "mes", "valor"],
             [[l, a, m, f"{v:.2f}"] for (l, a, m), v in sorted(mensal.items())])

    resumo = []
    for loja, _, _ in LOJAS:
        consumido = sum(t["valor"] for t in limpas if t["loja"] == loja and t["data"].year == 2026)
        pendentes = [t for t in limpas if t["loja"] == loja and t["data"].year == 2026 and not t["comprovante"]]
        creditado = 0.0
        for cartao in cartoes_por_loja[loja]:
            for mes in range(1, 12):
                consumo = consumo_cartao_mes.get((cartao, 2026, mes), 0.0)
                creditado += max(500, round(consumo * 1.1 / 50) * 50)
        resumo.append([loja, f"{consumido:.2f}", f"{creditado:.2f}", f"{creditado - consumido:.2f}", len(pendentes)])
    escrever(GABARITO / "resumo_2026.csv",
             ["loja", "consumido_2026", "creditado_2026", "saldo_2026", "pendentes_qtd_2026"], resumo)

    print(f"transações limpas: {len(limpas)} | linhas brutas: {len(brutas)} | recargas: {len(recargas)}")


if __name__ == "__main__":
    main()
