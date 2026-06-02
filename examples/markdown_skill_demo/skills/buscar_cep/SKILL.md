---
name: buscar_cep
description: Busca informações de endereço a partir de um CEP brasileiro. Use quando o usuário fornecer um CEP ou pedir informações sobre um endereço.
---

# Buscar CEP

Esta skill consulta a API ViaCEP para obter informações de endereço.

## Quando Usar

- Usuário fornece um CEP (formato: 00000-000 ou 00000000)
- Usuário pergunta "onde fica o CEP XXXXXX?"
- Usuário quer saber endereço, bairro, cidade de um CEP

## Parâmetros

- **cep**: CEP brasileiro (string, 8 dígitos, com ou sem hífen)

## Exemplo de Uso

```
Entrada: cep=01310-100
Saída esperada: 
{
  "cep": "01310-100",
  "logradouro": "Avenida Paulista",
  "bairro": "Bela Vista",
  "localidade": "São Paulo",
  "uf": "SP"
}
```

## Fluxo

1. Valide o formato do CEP (8 dígitos)
2. Chame o script `consultar_viacep.py`
3. Parseie o resultado JSON
4. Retorne as informações de forma legível

## Tratamento de Erros

- CEP inválido: "CEP deve conter 8 dígitos numéricos"
- CEP não encontrado: "CEP não encontrado na base dos Correios"
- Erro de API: "Serviço temporariamente indisponível"

## Formato de Resposta

Responda sempre em português brasileiro, de forma amigável:

"O CEP **01310-100** corresponde à **Avenida Paulista**, no bairro **Bela Vista**, em **São Paulo/SP**."
