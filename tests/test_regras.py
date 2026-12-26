from datetime import date
from decimal import Decimal

import pytest

from src import regras
from src.dados import carregar_cliente, carregar_produtos

cliente = carregar_cliente()
CONTAS, TRANSACOES = cliente["contas"], cliente["transacoes"]


def simular(valor):
    return regras.simular_compra(Decimal(str(valor)), CONTAS, TRANSACOES)


def test_resumo_mensal():
    assert regras.resumo_mensal(TRANSACOES) == {
        "renda_media": 4200,
        "gasto_medio": 2850,
        "sobra": 1350,
    }


def test_gastos_ignoram_pendentes_e_movimentacoes():
    gastos = regras.gastos_por_categoria(TRANSACOES)
    assert gastos["Delivery"] == 720
    assert regras.MOVIMENTACAO not in gastos
    assert sum(gastos.values()) == 2850 * 3


def test_dinheiro_livre_desconta_fatura_e_ignora_limite():
    assert regras.dinheiro_livre(CONTAS) == 1605


def test_fatura_aberta_bate_com_as_compras_do_ultimo_mes():
    compras = -sum(
        t["valor"]
        for t in TRANSACOES
        if t["conta"] == "cartao"
        and regras.eh_gasto(t)
        and not t["pendente"]
        and t["data"] >= date(2026, 11, 1)
    )
    fatura = next(c["fatura_aberta"] for c in CONTAS if c["tipo"] == "credito")
    assert compras == fatura


@pytest.mark.parametrize(
    "valor, resultado",
    [(675, "cabe"), (675.01, "aperta"), (1350, "aperta"), (1350.01, "nao_cabe")],
)
def test_limites_da_regra(valor, resultado):
    assert simular(valor)["resultado"] == resultado


def test_produtos_cobrem_os_tres_resultados():
    resultados = [simular(p["preco"])["resultado"] for p in carregar_produtos()]
    assert resultados == ["cabe"] * 3 + ["aperta"] + ["nao_cabe"] * 2


def test_parcelas():
    assert simular(899)["parcelas"] == {"quantidade": 2, "valor": Decimal("449.50")}
    assert simular(8100)["parcelas"]["quantidade"] == 12
    assert simular(8101)["parcelas"] is None


def test_pouco_dinheiro_na_conta_impede_a_compra():
    contas = [{"tipo": "corrente", "disponivel": Decimal(100)}]
    compra = regras.simular_compra(Decimal(200), contas, TRANSACOES)
    assert compra["resultado"] == "nao_cabe"


@pytest.mark.parametrize("valor", [0, -1, 100000.01])
def test_valor_invalido(valor):
    with pytest.raises(ValueError):
        simular(valor)
