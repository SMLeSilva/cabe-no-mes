from decimal import Decimal

import pytest

from src.interprete import interpretar_por_regras, pede_operacao, valores_citados


@pytest.mark.parametrize(
    "texto, valores",
    [
        ("R$ 3.499,00", ["3499.00"]),
        ("349,90 cabe?", ["349.90"]),
        ("custa 2 mil", ["2000"]),
        ("1.500 em 3x", ["1500"]),
        ("por 89.90.", ["89.90"]),
        ("tv de 43\" por 2199", ["2199"]),
        ("sem preço", []),
    ],
)
def test_valores_citados(texto, valores):
    assert valores_citados(texto) == [Decimal(v) for v in valores]


@pytest.mark.parametrize(
    "texto, ferramenta, argumentos",
    [
        ("posso comprar algo de 250?", "simular_compra", {"valor": 250.0, "descricao": ""}),
        ("a cafeteira cabe?", "simular_compra", {"valor": 349.9, "descricao": "Cafeteira"}),
        ("cafeteira de 200 cabe?", "simular_compra", {"valor": 200.0, "descricao": "Cafeteira"}),
        ("gastei muito com delivery?", "resumir_gastos", {"categoria": "Delivery"}),
        ("qual meu saldo?", "listar_contas", {}),
        ("mostra o extrato", "listar_transacoes", {}),
    ],
)
def test_regras(texto, ferramenta, argumentos):
    pedido = interpretar_por_regras(texto)
    assert (pedido.ferramenta, pedido.argumentos) == (ferramenta, argumentos)


def test_fora_do_tema():
    assert interpretar_por_regras("quem ganhou o jogo?") is None


@pytest.mark.parametrize(
    "texto", ["faz um pix de 50", "quero pagar minha fatura", "transfere 100 pra mim"]
)
def test_operacoes(texto):
    assert pede_operacao(texto)


def test_compra_nao_e_operacao():
    assert not pede_operacao("consigo pagar uma tv de 2000?")
