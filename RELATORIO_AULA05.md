# Relatório — Aula 05: testes que não testam

Arquivo analisado: `tests/test_ruins.py`.
Ambiente: Python 3.13 do `.venv` do projeto, `python -m pytest` (configuração em `pyproject.toml`).
Linha de base antes de qualquer alteração: `19 passed`.

Método aplicado a cada teste:

1. Introduzir no código de produção uma alteração propositalmente errada.
2. Rodar o teste original → **passa** (prova de que ele não protege nada).
3. Reescrever o teste.
4. Rodar o teste reescrito com o código ainda errado → **falha**.
5. Restaurar o código original (`git checkout -- <arquivo>`, conferido com `git diff src/` vazio) e rodar de novo → **passa**.

Os resultados abaixo são trechos da saída real do pytest em cada etapa.

---

## Teste 1 — `test_aplica_cupom`

### Problema identificado

```python
def test_aplica_cupom():
    resultado = aplica_cupom(100, "PROMO10")
    assert resultado == aplica_cupom(100, "PROMO10")
```

É uma tautologia: compara a função com ela mesma. Só verifica que `aplica_cupom` é determinística e que não lança exceção. Qualquer cálculo de desconto, por mais errado que seja, produz o mesmo resultado nas duas chamadas e o teste passa.

### Alteração incorreta usada como prova (`src/descontos/cupom.py`)

O desconto vira acréscimo:

```diff
-    return arredonda_moeda(valor * (1 - desconto))
+    return arredonda_moeda(valor * (1 + desconto))
```

### Execução do teste original com o código incorreto

```
tests/test_ruins.py::test_aplica_cupom PASSED                            [100%]
============================== 1 passed in 0.06s ==============================
```

### Teste reescrito

```python
def test_aplica_cupom_promo10_da_dez_por_cento_de_desconto():
    # PROMO10 = 10% de desconto: R$ 100,00 -> R$ 90,00
    resultado = aplica_cupom(100, "PROMO10")

    assert resultado == 90.0
```

O valor esperado (90.0) vem da regra de negócio (`PROMO10` = 10%), não da própria função.

### Execução do teste reescrito com o código incorreto

```
>       assert resultado == 90.0
E       assert 110.0 == 90.0
FAILED tests/test_ruins.py::test_aplica_cupom_promo10_da_dez_por_cento_de_desconto
============================== 1 failed in 0.14s ==============================
```

### Após restaurar o código original

```
tests/test_ruins.py::test_aplica_cupom_promo10_da_dez_por_cento_de_desconto PASSED [100%]
============================== 1 passed in 0.04s ==============================
```

---

## Teste 2 — `test_cupom_invalido`

### Problema identificado

```python
def test_cupom_invalido():
    try:
        aplica_cupom(100, "XYZ")
    except Exception:
        pass
```

Não tem nenhuma asserção. Se a função lançar exceção, o `except Exception` engole; se não lançar, o teste também termina sem erro. Ele passa em qualquer cenário — inclusive se o cupom inexistente for aceito silenciosamente ou se a exceção lançada for de um tipo errado (ex.: `KeyError` em vez de `CupomInvalido`).

### Alteração incorreta usada como prova (`src/descontos/cupom.py`)

Cupom inexistente deixa de ser rejeitado e o valor é devolvido sem desconto:

```diff
     if codigo_normalizado not in CUPONS:
-        raise CupomInvalido(f"Cupom inexistente: {codigo!r}")
+        return valor
```

### Execução do teste original com o código incorreto

```
tests/test_ruins.py::test_cupom_invalido PASSED                          [100%]
============================== 1 passed in 0.04s ==============================
```

### Teste reescrito

```python
def test_cupom_inexistente_lanca_cupom_invalido():
    with pytest.raises(CupomInvalido, match="inexistente"):
        aplica_cupom(100, "XYZ")
```

Exige a exceção de negócio específica (`CupomInvalido`, de `erros.py`) e que a mensagem seja a de cupom inexistente — não a de "vale só no primeiro pedido".

### Execução do teste reescrito com o código incorreto

```
>       with pytest.raises(CupomInvalido, match="inexistente"):
E       Failed: DID NOT RAISE CupomInvalido
FAILED tests/test_ruins.py::test_cupom_inexistente_lanca_cupom_invalido - Fai...
============================== 1 failed in 0.13s ==============================
```

### Após restaurar o código original

```
tests/test_ruins.py::test_cupom_inexistente_lanca_cupom_invalido PASSED  [100%]
============================== 1 passed in 0.04s ==============================
```

---

## Teste 3 — `test_frete`

### Problema identificado

```python
def test_frete():
    assert calcula_frete(total=200, peso=3) is not None
```

O `is not None` só checa se o retorno é diferente de `None`; não confere qual valor foi devolvido. Com a mutação abaixo, `calcula_frete(total=200, peso=3)` devolveu 7.5 quando deveria devolver 0.0 (o pedido tem direito a frete grátis), e o teste original passou mesmo assim, porque 7.5 também é diferente de `None`. A regra de negócio (frete grátis a partir de R$ 150, senão R$ 2,50/kg) não é verificada em nenhum ponto.

### Alteração incorreta usada como prova (`src/frete.py`)

A regra de frete grátis é removida: pedidos acima do limite passam a pagar por peso.

```diff
     if total >= FRETE_GRATIS_A_PARTIR_DE:
-        return 0.0
+        return arredonda_moeda(peso * TARIFA_POR_KG)
```

### Execução do teste original com o código incorreto

```
tests/test_ruins.py::test_frete PASSED                                   [100%]
============================== 1 passed in 0.04s ==============================
```

### Teste reescrito

```python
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
```

Mantém o cenário original (total 200, peso 3) com o valor exato esperado e acrescenta o limite (150, inclusivo, conforme `>=` e a docstring "a partir de R$ 150") e um caso logo abaixo dele, que cobra a tarifa por kg.

### Execução do teste reescrito com o código incorreto

```
test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[200-3-0.0] FAILED [ 33%]
test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[150-3-0.0] FAILED [ 66%]
test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[149.99-3-7.5] PASSED [100%]
E       assert 7.5 == 0.0
E        +  where 7.5 = calcula_frete(total=200, peso=3)
E       assert 7.5 == 0.0
E        +  where 7.5 = calcula_frete(total=150, peso=3)
========================= 2 failed, 1 passed in 0.15s =========================
```

(O caso de R$ 149,99 passa com o bug porque abaixo do limite o comportamento não foi alterado — esperado.)

### Após restaurar o código original

```
test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[200-3-0.0] PASSED [ 33%]
test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[150-3-0.0] PASSED [ 66%]
test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[149.99-3-7.5] PASSED [100%]
============================== 3 passed in 0.04s ==============================
```

---

## Teste 4 — `test_total_carrinho`

### Problema identificado

```python
def test_total_carrinho():
    c = Carrinho()
    c.adicionar("caneca", preco=30.0, quantidade=2)
    assert c.total() == c.total()
```

Mesma tautologia do teste 1: compara `total()` com ele mesmo. Qualquer fórmula de total produz o mesmo número nas duas chamadas, então o teste não verifica o cálculo.

### Alteração incorreta usada como prova (`src/carrinho.py`)

O total passa a ignorar a quantidade:

```diff
         for item in self._itens:
-            total += item.preco * item.quantidade
+            total += item.preco
```

### Execução do teste original com o código incorreto

```
tests/test_ruins.py::test_total_carrinho PASSED                          [100%]
============================== 1 passed in 0.04s ==============================
```

### Teste reescrito

```python
def test_total_carrinho_multiplica_preco_pela_quantidade():
    c = Carrinho()
    c.adicionar("caneca", preco=30.0, quantidade=2)

    # 2 canecas x R$ 30,00 = R$ 60,00
    assert c.total() == 60.0
```

### Execução do teste reescrito com o código incorreto

```
>       assert c.total() == 60.0
E       assert 30.0 == 60.0
FAILED tests/test_ruins.py::test_total_carrinho_multiplica_preco_pela_quantidade
============================== 1 failed in 0.14s ==============================
```

### Após restaurar o código original

```
tests/test_ruins.py::test_total_carrinho_multiplica_preco_pela_quantidade PASSED [100%]
============================== 1 passed in 0.04s ==============================
```

---

## Padrão comum aos quatro testes

| Teste original | Defeito | Correção |
|---|---|---|
| `test_aplica_cupom` | Compara a função com ela mesma (tautologia) | Valor esperado vindo da regra: 90.0 |
| `test_cupom_invalido` | Nenhuma asserção; `except Exception: pass` engole tudo | `pytest.raises(CupomInvalido, match=...)` |
| `test_frete` | `is not None` — asserção fraca demais | Valores exatos, incluindo o limite de R$ 150 |
| `test_total_carrinho` | Compara a função com ela mesma (tautologia) | Valor esperado calculado à mão: 60.0 |

Um teste só protege uma regra se o valor esperado vier **de fora** do código testado (da especificação) e se a asserção for específica o bastante para que uma implementação errada a quebre.

## Estado final

- Código de produção (`src/`) sem alterações em relação ao commit de partida.
- Arquivos alterados: `tests/test_ruins.py` (testes reescritos) e `RELATORIO_AULA05.md` (este relatório, novo).
- Suíte completa após as mudanças: ver seção abaixo.

### Execução final da suíte completa

`python -m pytest -v`, com o código de produção original:

```
tests/test_ruins.py::test_aplica_cupom_promo10_da_dez_por_cento_de_desconto PASSED [ 76%]
tests/test_ruins.py::test_cupom_inexistente_lanca_cupom_invalido PASSED  [ 80%]
tests/test_ruins.py::test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[200-3-0.0] PASSED [ 85%]
tests/test_ruins.py::test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[150-3-0.0] PASSED [ 90%]
tests/test_ruins.py::test_frete_gratis_a_partir_de_150_senao_tarifa_por_kg[149.99-3-7.5] PASSED [ 95%]
tests/test_ruins.py::test_total_carrinho_multiplica_preco_pela_quantidade PASSED [100%]

============================= 21 passed in 0.07s ==============================
```

21 testes (eram 19: o teste de frete agora tem 3 casos parametrizados em vez de 1). `git status` mostra só `tests/test_ruins.py` modificado e `RELATORIO_AULA05.md` novo; `src/` sem diferenças.
