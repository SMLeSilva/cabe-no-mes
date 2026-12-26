from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Literal

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field

from src import regras
from src.dados import carregar_cliente

Categoria = Literal[
    "Moradia e contas", "Mercado", "Delivery", "Transporte", "Saúde", "Lazer"
]

servidor = FastMCP(
    "cabe-no-mes",
    instructions=(
        "Consulta contas, gastos e compras de uma cliente fictícia. "
        "Só leitura: não paga, não transfere e não contrata nada."
    ),
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    ),
)


def _simples(valor):
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {chave: _simples(item) for chave, item in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_simples(item) for item in valor]
    return valor


def _com_origem(dados, registros):
    cliente = carregar_cliente()
    datas = [t["data"] for t in cliente["transacoes"]]
    return _simples(
        {
            **dados,
            "origem": {
                "arquivo": "data/cliente.json",
                "de": min(datas),
                "ate": cliente["data_referencia"],
                "registros": registros,
            },
        }
    )


@servidor.tool()
def listar_contas() -> dict[str, Any]:
    """Mostra as contas da cliente: saldo e disponível da corrente e da poupança, fatura aberta e limite do cartão. Use para perguntas sobre saldo, quanto tem, contas, fatura ou limite."""
    contas = carregar_cliente()["contas"]
    return _com_origem(
        {"contas": contas, "livre_na_conta": regras.dinheiro_livre(contas)},
        len(contas),
    )


@servidor.tool()
def listar_transacoes(
    limite: Annotated[int, Field(ge=1, le=30, description="Quantas mostrar")] = 5,
    categoria: Annotated[
        Categoria | None, Field(description="Filtra por uma categoria de gasto")
    ] = None,
) -> dict[str, Any]:
    """Lista as transações mais recentes, com as pendentes marcadas. Use quando pedirem extrato, últimas compras ou movimentações."""
    transacoes = [
        t
        for t in carregar_cliente()["transacoes"]
        if categoria in (None, t["categoria"])
    ]
    recentes = sorted(transacoes, key=lambda t: t["data"], reverse=True)[:limite]
    return _com_origem(
        {"transacoes": recentes, "categoria": categoria}, len(recentes)
    )


@servidor.tool()
def resumir_gastos(
    categoria: Annotated[
        Categoria | None, Field(description="Detalha uma categoria, mês a mês")
    ] = None,
) -> dict[str, Any]:
    """Soma os gastos confirmados por categoria e por mês. Use para perguntas sobre quanto gastou, onde gasta mais ou se gastou muito com algo."""
    transacoes = carregar_cliente()["transacoes"]
    gastos = [
        t for t in transacoes if regras.eh_gasto(t) and not t["pendente"]
    ]
    if categoria:
        gastos = [t for t in gastos if t["categoria"] == categoria]
    return _com_origem(
        {
            "categoria": categoria,
            "por_categoria": regras.gastos_por_categoria(gastos),
            "por_mes": regras.gastos_por_mes(transacoes, categoria),
            **regras.resumo_mensal(transacoes),
        },
        len(gastos),
    )


@servidor.tool()
def simular_compra(
    valor: Annotated[
        float, Field(gt=0, le=100000, description="Preço da compra em reais")
    ],
    descricao: Annotated[
        str, Field(max_length=80, description="Nome do produto, se foi citado")
    ] = "",
) -> dict[str, Any]:
    """Diz se uma compra cabe no mês, comparando o preço com a sobra média e com o dinheiro livre na conta. Use quando perguntarem se podem comprar algo ou se um valor cabe."""
    cliente = carregar_cliente()
    simulacao = regras.simular_compra(
        Decimal(str(valor)), cliente["contas"], cliente["transacoes"]
    )
    return _com_origem(
        {"descricao": descricao.strip(), **simulacao}, len(cliente["transacoes"])
    )
