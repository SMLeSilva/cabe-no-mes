import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal

from src.dados import carregar_produtos

VALOR = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?:\s*(mil|k)\b)?(?![\w%])"
)
NUMERO_SEM_PRECO = re.compile(
    r"\b\d+\s*(?:x|vezes|parcelas|dias?|mes(?:es)?|anos?|polegadas|unidades)\b|\b\d+\s*\""
)
OPERACOES = re.compile(
    r"\b(transferir|transfere|transfira|pix|emprestimo|investir|invista|sacar|"
    r"pagar (?:a |o |minha |meu )?(?:fatura|boleto|conta)|"
    r"pague|contratar|aumentar (?:o |meu )?limite)\b"
)
CATEGORIAS = {
    "Delivery": ("delivery", "ifood", "comida pronta"),
    "Mercado": ("mercado", "supermercado"),
    "Transporte": ("transporte", "uber", "onibus"),
    "Saúde": ("saude", "farmacia", "academia"),
    "Lazer": ("lazer", "streaming"),
    "Moradia e contas": ("moradia", "aluguel", "energia", "internet", "celular"),
}
PALAVRAS = (
    ("listar_transacoes", ("transac", "extrato", "ultimas compras", "movimentac")),
    ("resumir_gastos", ("gast", "categoria")),
    ("listar_contas", ("saldo", "conta", "fatura", "limite", "disponivel", "quanto tenho", "quanto eu tenho")),
)


@dataclass
class Pedido:
    ferramenta: str
    argumentos: dict = field(default_factory=dict)


def normalizar(texto):
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sem_acento if not unicodedata.combining(c))


def valores_citados(texto):
    limpo = NUMERO_SEM_PRECO.sub(" ", normalizar(texto))
    valores = []
    for numero, multiplicador in VALOR.findall(limpo):
        if "," in numero or re.fullmatch(r"\d{1,3}(\.\d{3})+", numero):
            numero = numero.replace(".", "").replace(",", ".")
        valor = Decimal(numero)
        valores.append(valor * 1000 if multiplicador else valor)
    return valores


def produto_citado(texto):
    limpo = normalizar(texto)
    for produto in carregar_produtos():
        if any(re.search(rf"\b{re.escape(a)}\b", limpo) for a in produto["apelidos"]):
            return produto
    return None


def pede_operacao(texto):
    return bool(OPERACOES.search(normalizar(texto)))


def categoria_citada(texto):
    limpo = normalizar(texto)
    for categoria, palavras in CATEGORIAS.items():
        if any(re.search(rf"\b{p}\b", limpo) for p in palavras):
            return categoria
    return None


def preco_da_pergunta(texto):
    valores = [v for v in valores_citados(texto) if v > 0]
    produto = produto_citado(texto)
    if len(valores) == 1:
        return valores[0], produto["nome"] if produto else ""
    if not valores and produto:
        return produto["preco"], produto["nome"]
    return None, ""


def interpretar_por_regras(texto):
    limpo = normalizar(texto)
    valor, descricao = preco_da_pergunta(texto)
    fala_de_compra = re.search(
        r"\b(cabe|caberia|compr\w*|posso|consigo|levar|da pra|rola)\b", limpo
    )
    if valor and (fala_de_compra or produto_citado(texto)):
        return Pedido(
            "simular_compra", {"valor": float(valor), "descricao": descricao}
        )
    for ferramenta, palavras in PALAVRAS:
        if any(re.search(rf"\b{p}", limpo) for p in palavras):
            categoria = categoria_citada(texto)
            if categoria and ferramenta != "listar_contas":
                return Pedido(ferramenta, {"categoria": categoria})
            return Pedido(ferramenta)
    return None
