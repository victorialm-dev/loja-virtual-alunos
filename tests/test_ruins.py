"""Testes "que não testam": exercício da Aula 05.

Todos passam. Prove, alterando o código para uma versão errada, que
eles não protegem nada. Depois reescreva cada um.
"""

import pytest

from carrinho import Carrinho
from descontos.cupom import aplica_cupom
from erros import CupomInvalido
from frete import calcula_frete


def test_aplica_cupom_promo10_da_dez_por_cento_de_desconto():
    # PROMO10 = 10% de desconto: R$ 100,00 -> R$ 90,00
    resultado = aplica_cupom(100, "PROMO10")

    assert resultado == 90.0


def test_cupom_inexistente_lanca_cupom_invalido():
    with pytest.raises(CupomInvalido, match="inexistente"):
        aplica_cupom(100, "XYZ")


@pytest.mark.parametrize(
    "total, peso, frete_esperado",
    [
        (200, 3, 0.0),  # acima de R$ 150: frete grátis
        (150, 3, 0.0),  # exatamente R$ 150: frete grátis (limite inclusivo)
        (149.99, 3, 7.5),  # abaixo de R$ 150: 3 kg x R$ 2,50
    ],
)
def test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg(total, peso, frete_esperado):
    assert calcula_frete(total=total, peso=peso) == frete_esperado


def test_total_carrinho_multiplica_preco_pela_quantidade():
    c = Carrinho()
    c.adicionar("caneca", preco=30.0, quantidade=2)

    # 2 canecas x R$ 30,00 = R$ 60,00
    assert c.total() == 60.0
