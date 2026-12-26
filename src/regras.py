from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

RENDA = "Renda"
MOVIMENTACAO = "Movimentação entre contas"
MAX_PARCELAS = 12
PARTE_CONFORTAVEL = Decimal("0.5")
VALOR_MAXIMO = Decimal("100000")


def arredondar(valor):
    return Decimal(valor).quantize(Decimal("0.01"), ROUND_HALF_UP)


def _confirmadas(transacoes):
    return [t for t in transacoes if not t["pendente"]]


def eh_gasto(transacao):
    return (
        transacao["valor"] < 0
        and transacao["categoria"] not in (RENDA, MOVIMENTACAO)
    )


def meses_do_periodo(transacoes):
    return sorted({t["data"].strftime("%Y-%m") for t in _confirmadas(transacoes)})


def gastos_por_categoria(transacoes):
    totais = defaultdict(Decimal)
    for transacao in filter(eh_gasto, _confirmadas(transacoes)):
        totais[transacao["categoria"]] += -transacao["valor"]
    return dict(sorted(totais.items(), key=lambda item: (-item[1], item[0])))


def gastos_por_mes(transacoes, categoria=None):
    totais = {mes: Decimal(0) for mes in meses_do_periodo(transacoes)}
    for transacao in filter(eh_gasto, _confirmadas(transacoes)):
        if categoria in (None, transacao["categoria"]):
            totais[transacao["data"].strftime("%Y-%m")] += -transacao["valor"]
    return totais


def resumo_mensal(transacoes):
    quantidade = len(meses_do_periodo(transacoes))
    if not quantidade:
        raise ValueError("Não há transações confirmadas para calcular.")
    renda = sum(
        (t["valor"] for t in _confirmadas(transacoes) if t["categoria"] == RENDA),
        Decimal(0),
    )
    gasto = sum(gastos_por_categoria(transacoes).values(), Decimal(0))
    renda_media = arredondar(renda / quantidade)
    gasto_medio = arredondar(gasto / quantidade)
    return {
        "renda_media": renda_media,
        "gasto_medio": gasto_medio,
        "sobra": renda_media - gasto_medio,
    }


def dinheiro_livre(contas):
    corrente = sum(
        (c["disponivel"] for c in contas if c["tipo"] == "corrente"), Decimal(0)
    )
    fatura = sum(
        (c["fatura_aberta"] for c in contas if c["tipo"] == "credito"), Decimal(0)
    )
    return corrente - fatura


def simular_compra(valor, contas, transacoes):
    valor = arredondar(valor)
    if not 0 < valor <= VALOR_MAXIMO:
        raise ValueError("O valor precisa ser maior que zero e de até R$ 100.000,00.")
    resumo = resumo_mensal(transacoes)
    livre = dinheiro_livre(contas)
    sobra = max(resumo["sobra"], Decimal(0))
    confortavel = sobra * PARTE_CONFORTAVEL

    if valor <= confortavel and valor <= livre:
        resultado = "cabe"
    elif valor <= sobra and valor <= livre:
        resultado = "aperta"
    else:
        resultado = "nao_cabe"

    parcelas = None
    if resultado != "cabe":
        parcelas = next(
            (
                {"quantidade": n, "valor": arredondar(valor / n)}
                for n in range(2, MAX_PARCELAS + 1)
                if arredondar(valor / n) <= confortavel
            ),
            None,
        )
    return {
        **resumo,
        "valor": valor,
        "livre_na_conta": livre,
        "parte_da_sobra": arredondar(valor / sobra * 100) if sobra else None,
        "resultado": resultado,
        "parcelas": parcelas,
    }
