from decimal import ROUND_HALF_UP, Decimal

AJUDA = (
    "Eu consigo dizer se uma compra cabe no mês, mostrar contas e saldos, "
    "somar gastos por categoria e listar as últimas transações."
)
AVISO = "Simulação com dados fictícios, não é recomendação financeira."


def reais(valor):
    valor = Decimal(str(valor)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    texto = f"{abs(valor):,.2f}".translate(str.maketrans(",.", ".,"))
    return f"{'-' if valor < 0 else ''}R$ {texto}"


def _resposta(texto, origem=None, ferramenta=None, argumentos=None, dados=None):
    return {
        "texto": texto,
        "escolha": origem,
        "ferramenta": ferramenta,
        "argumentos": argumentos or {},
        "dados": dados,
    }


def so_consulta():
    return _resposta(
        "Eu só consulto e simulo. Não pago, não transfiro e não contrato nada."
    )


def nao_entendi(origem):
    return _resposta(f"Não consegui ligar essa pergunta a nada que eu faça. {AJUDA}", origem)


def falta_preco(origem):
    return _resposta(
        "Me diga o preço para eu fazer a conta. "
        "Por exemplo: uma compra de R$ 250 cabe no meu mês?",
        origem,
    )


def pedido_invalido(origem):
    return _resposta(
        "Não consegui fazer essa conta. Tente um valor maior que zero e de até R$ 100.000,00.",
        origem,
    )


def montar(pedido, dados, origem):
    texto = {
        "listar_contas": _contas,
        "listar_transacoes": _transacoes,
        "resumir_gastos": _gastos,
        "simular_compra": _compra,
    }[pedido.ferramenta](dados)
    return _resposta(texto, origem, pedido.ferramenta, pedido.argumentos, dados)


def _contas(dados):
    return (
        f"Na conta corrente, descontando a fatura em aberto do cartão, "
        f"você tem {reais(dados['livre_na_conta'])} livres. "
        "O limite do cartão não entra, porque não é dinheiro seu."
    )


def _transacoes(dados):
    quantidade = len(dados["transacoes"])
    if not quantidade:
        return "Não encontrei transações com esse filtro."
    onde = f" de {dados['categoria']}" if dados["categoria"] else ""
    if quantidade == 1:
        return f"Esta é a transação mais recente{onde}."
    return f"Estas são as {quantidade} transações mais recentes{onde}."


def _gastos(dados):
    meses = len(dados["por_mes"])
    if dados["categoria"]:
        total = sum(dados["por_mes"].values())
        return (
            f"Você gastou {reais(total)} com {dados['categoria']} em {meses} meses, "
            f"uma média de {reais(total / meses)} por mês."
        )
    maior, valor = next(iter(dados["por_categoria"].items()))
    return (
        f"Você gasta em média {reais(dados['gasto_medio'])} por mês. "
        f"O maior peso é {maior}, com {reais(valor)} em {meses} meses."
    )


def _compra(dados):
    nome = dados["descricao"] or "A compra"
    inicio = f"{nome[:1].upper()}{nome[1:]} de {reais(dados['valor'])}"
    if dados["resultado"] == "cabe":
        parte = Decimal(str(dados["parte_da_sobra"])).quantize(Decimal(1), ROUND_HALF_UP)
        texto = f"Cabe. {inicio} usa {max(parte, 1)}% do que sobra no seu mês."
    elif dados["resultado"] == "aperta":
        texto = f"Aperta. {inicio} leva mais da metade do que sobra no seu mês."
    elif dados["valor"] > dados["sobra"]:
        texto = f"Não cabe à vista. {inicio} passa do que sobra no seu mês."
    else:
        texto = f"Não cabe à vista. {inicio} passa do dinheiro livre na conta."
    if dados["parcelas"]:
        texto += (
            f" Em {dados['parcelas']['quantidade']}x de "
            f"{reais(dados['parcelas']['valor'])}, sem juros, ficaria confortável."
        )
    elif dados["resultado"] != "cabe":
        texto += " Nem em 12x sem juros ficaria confortável."
    return f"{texto} {AVISO}"
