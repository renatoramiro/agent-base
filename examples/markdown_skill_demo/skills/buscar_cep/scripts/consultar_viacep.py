#!/usr/bin/env python3
"""Script auxiliar para consultar CEP na API ViaCEP."""

import argparse
import json
import sys
import urllib.request
from urllib.error import HTTPError, URLError


def consultar_cep(cep: str) -> dict:
    """Consulta CEP na API ViaCEP."""
    # Remove caracteres não numéricos
    cep_limpo = ''.join(filter(str.isdigit, cep))
    
    if len(cep_limpo) != 8:
        return {
            "erro": True,
            "mensagem": "CEP deve conter 8 dígitos numéricos"
        }
    
    url = f"https://viacep.com.br/ws/{cep_limpo}/json/"
    
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            
            if 'erro' in data:
                return {
                    "erro": True,
                    "mensagem": "CEP não encontrado na base dos Correios"
                }
            
            return {
                "erro": False,
                "cep": data.get('cep'),
                "logradouro": data.get('logradouro'),
                "complemento": data.get('complemento'),
                "bairro": data.get('bairro'),
                "localidade": data.get('localidade'),
                "uf": data.get('uf'),
                "ibge": data.get('ibge'),
            }
    
    except HTTPError as e:
        return {
            "erro": True,
            "mensagem": f"Erro HTTP: {e.code}"
        }
    except URLError:
        return {
            "erro": True,
            "mensagem": "Serviço temporariamente indisponível"
        }
    except Exception as e:
        return {
            "erro": True,
            "mensagem": f"Erro inesperado: {str(e)}"
        }


def main():
    parser = argparse.ArgumentParser(description='Consulta CEP na ViaCEP')
    parser.add_argument('--cep', required=True, help='CEP para consultar')
    args = parser.parse_args()
    
    resultado = consultar_cep(args.cep)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
