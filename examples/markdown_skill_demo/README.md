# 📄 Markdown Skill Demo

Demonstração de **SKILL.md** — skills em formato Markdown com YAML frontmatter.

## Estrutura

```
markdown_skill_demo/
├── agent.yaml
└── skills/
    └── buscar_cep/
        ├── SKILL.md              # Instruções + metadata
        └── scripts/
            └── consultar_viacep.py # Script auxiliar
```

## Formato SKILL.md

```markdown
---
name: buscar_cep
description: Busca informações de endereço a partir de um CEP
---

# Buscar CEP

## Quando Usar
- Usuário fornece um CEP
- Pergunta sobre endereço

## Parâmetros
- **cep**: CEP brasileiro (8 dígitos)

## Fluxo
1. Valide o CEP
2. Chame o script `consultar_viacep.py`
3. Parseie JSON
4. Retorne informações
```

## Como Funciona

1. **Auto-descoberta**: O registry detecta `SKILL.md` automaticamente
2. **Parsing**: Extrai YAML frontmatter + instruções markdown
3. **Recursos**: Descobre scripts/, references/, assets/
4. **Execução**: LLM recebe instruções + pode chamar scripts

## Testando

```bash
cd examples/markdown_skill_demo
agent-base run .

# Interaja:
> Qual o endereço do CEP 01310-100?
> Busque informações do CEP 30140-000
```

## Diferença do Python Skills

| Aspecto | Python @skill | Markdown SKILL.md |
|---------|--------------|-------------------|
| Execução | Código direto | Instruções + scripts |
| Flexibilidade | Determinística | Adaptativa (LLM decide) |
| Manutenção | Código | Documentação viva |
| Caso de uso | APIs, cálculos | Workflows, decisões |

## Quando Usar SKILL.md

- ✅ Workflows complexos com decisões
- ✅ Integrações que precisam de contexto
- ✅ Tarefas criativas/subjetivas
- ✅ Documentação que evolui com o uso
- ✅ Casos onde o LLM deve "pensar" antes de agir

## Recursos Suportados

- `scripts/` — Scripts executáveis (Python, bash, etc.)
- `references/` — Documentação markdown adicional
- `assets/` — Arquivos estáticos (templates, etc.)

---

**🎯 Este exemplo demonstra:** Skills em Markdown funcionando junto com skills Python!
