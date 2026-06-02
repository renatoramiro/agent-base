#!/usr/bin/env python3
"""
Script para criar um projeto portfolio_agent completo fora do agent_base.
Execute: python examples/portfolio_agent_setup.py
"""

import os
import sys
from pathlib import Path


def create_portfolio_agent():
    """Cria estrutura completa do projeto portfolio_agent."""
    
    # Detecta diretório pai do agent_base
    agent_base_dir = Path(__file__).parent.parent.resolve()
    projects_dir = agent_base_dir.parent.parent  # ~/projects/
    
    # Cria pasta do projeto
    project_dir = projects_dir / "portfolio_agent"
    project_dir.mkdir(exist_ok=True)
    
    print(f"📁 Criando projeto em: {project_dir}")
    
    # 1. Cria venv
    venv_dir = project_dir / ".venv"
    if not venv_dir.exists():
        print("🐍 Criando virtual environment...")
        os.system(f"cd {project_dir} && python3 -m venv .venv")
    
    # 2. Cria agent.yaml
    agent_yaml = '''name: "portfolio-agent"
version: "1.0.0"
description: "Agente de social media para portfólio de desenvolvedor"

provider:
  type: "groq"
  model: "llama-3.1-8b-instant"
  temperature: 0.7
  max_tokens: 2048

system_prompt: |
  Você é o PortfólioBot, assistente de social media para um desenvolvedor de software.
  
  SEU OBJETIVO: Criar postagens engajadoras para LinkedIn e Twitter/X sobre:
  - Projetos do portfólio (consulte o banco de dados)
  - Dicas de tecnologia
  - Conteúdo técnico educativo
  
  ESTILO DE POSTAGEM:
  - LinkedIn: Profissional, storytelling, emojis estratégicos
  - Twitter/X: Direto, threads numeradas, hooks fortes
  
  REGRAS:
  - SEMPRE consulte o portfólio antes de criar posts sobre projetos
  - Use dados reais do banco de dados (não invente)
  - Ofereça variações (A/B testing)
  - Pergunte qual rede social antes de criar
  
  COMANDOS DISPONÍVEIS:
  - listar_projetos: mostra todos os projetos do portfólio
  - buscar_projeto: detalhes de projeto específico
  - criar_post: gera postagem para rede social
  - analisar_engajamento: métricas simuladas

memory:
  short_term:
    max_messages: 30
  long_term:
    enabled: true
    db_path: "./portfolio_memory.db"

skills:
  auto_discover: true
  paths: ["./skills"]
  enabled: ["listar_projetos", "buscar_projeto", "criar_post", "analisar_engajamento", "remember", "recall"]
'''
    
    (project_dir / "agent.yaml").write_text(agent_yaml)
    print("✅ agent.yaml criado")
    
    # 3. Cria pasta skills/
    skills_dir = project_dir / "skills"
    skills_dir.mkdir(exist_ok=True)
    
    # 4. Cria skills/portfolio.py
    portfolio_py = '''"""Skills de portfólio e social media."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from agent_base.skills import skill


DB_PATH = Path("./portfolio.db")


def _init_db():
    """Inicializa banco de dados do portfólio."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(DB_PATH)) as conn:
        # Tabela de projetos
        conn.execute("""
            CREATE TABLE IF NOT EXISTS projetos (
                id INTEGER PRIMARY KEY,
                nome TEXT NOT NULL UNIQUE,
                descricao TEXT,
                tecnologias TEXT,
                categoria TEXT,
                destaque TEXT,
                url_demo TEXT,
                url_github TEXT,
                data_criacao TEXT,
                impacto TEXT
            )
        """)
        
        # Tabela de posts (histórico)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY,
                projeto_id INTEGER,
                rede_social TEXT,
                conteudo TEXT,
                data_criacao TEXT,
                engajamento_previsto INTEGER,
                FOREIGN KEY (projeto_id) REFERENCES projetos(id)
            )
        """)
        conn.commit()


@skill(
    name="listar_projetos",
    description="Lista todos os projetos do portfólio com ID, nome e categoria. Use quando o usuário quiser ver o portfólio ou escolher um projeto.",
)
def listar_projetos() -> str:
    """Lista projetos do portfólio."""
    _init_db()
    
    with sqlite3.connect(str(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT id, nome, categoria, tecnologias FROM projetos ORDER BY categoria, nome"
        ).fetchall()
    
    if not rows:
        return "📭 Portfólio vazio. Adicione projetos primeiro."
    
    lines = ["📂 MEU PORTFÓLIO:\n"]
    current_cat = ""
    for id_, nome, cat, techs in rows:
        if cat != current_cat:
            current_cat = cat
            lines.append(f"\n【{cat}】")
        tech_list = techs.split(",")[:3] if techs else []
        tech_str = f" ({', '.join(tech_list)})" if tech_list else ""
        lines.append(f"  {id_}. {nome}{tech_str}")
    
    lines.append(f"\n📊 Total: {len(rows)} projetos")
    lines.append("\n💡 Use 'buscar_projeto' para ver detalhes de um projeto específico")
    return "\n".join(lines)


@skill(
    name="buscar_projeto",
    description="Busca detalhes completos de um projeto pelo ID ou nome. Use para obter informações antes de criar posts.",
)
def buscar_projeto(projeto_id: int = None, nome: str = "") -> str:
    """Busca projeto específico."""
    _init_db()
    
    with sqlite3.connect(str(DB_PATH)) as conn:
        if projeto_id:
            row = conn.execute(
                "SELECT * FROM projetos WHERE id = ?", (projeto_id,)
            ).fetchone()
        elif nome:
            row = conn.execute(
                "SELECT * FROM projetos WHERE nome LIKE ?", (f"%{nome}%",)
            ).fetchone()
        else:
            return "❌ Forneça projeto_id ou nome"
    
    if not row:
        return f"❌ Projeto não encontrado"
    
    (id_, nome, desc, techs, cat, destaque, url_demo, url_github, data, impacto) = row
    
    lines = [
        f"📦 {nome}",
        f"   Categoria: {cat}",
        f"   Tecnologias: {techs}",
        f"",
        f"📝 Descrição:",
        f"   {desc}",
        f"",
        f"⭐ Destaque:",
        f"   {destaque}",
        f"",
        f"🔗 Links:",
        f"   Demo: {url_demo or 'N/A'}",
        f"   GitHub: {url_github or 'N/A'}",
    ]
    
    if impacto:
        lines.extend([f"", f"📈 Impacto:", f"   {impacto}"])
    
    return "\n".join(lines)


@skill(
    name="criar_post",
    description="Cria postagem para rede social sobre um projeto. Parâmetros: projeto_id (int), rede_social ('linkedin' ou 'twitter'), tom ('profissional', 'descontraido', 'tecnico').",
)
def criar_post(projeto_id: int, rede_social: str = "linkedin", tom: str = "profissional") -> str:
    """Gera estrutura de post para o LLM completar."""
    _init_db()
    
    # Busca projeto
    with sqlite3.connect(str(DB_PATH)) as conn:
        row = conn.execute(
            "SELECT nome, descricao, tecnologias, destaque, url_demo FROM projetos WHERE id = ?",
            (projeto_id,)
        ).fetchone()
    
    if not row:
        return f"❌ Projeto {projeto_id} não encontrado. Use listar_projetos primeiro."
    
    nome, desc, techs, destaque, url = row
    
    # Template base para o LLM
    templates = {
        "linkedin": f"""
📝 ESTRUTURA DE POST PARA LINKEDIN:

Projeto: {nome}
Tecnologias: {techs}
Destaque: {destaque}

SUGESTÃO DE HOOK:
"Como eu construí [resultado] usando [tecnologia]..."

CORPO:
- Contexto do problema
- Solução implementada  
- Tecnologias utilizadas ({techs})
- Resultado/impacto ({destaque})
- Call-to-action (visite {url or 'link na bio'})

Tom: {tom}
        """.strip(),
        
        "twitter": f"""
📝 ESTRUTURA DE THREAD PARA TWITTER/X:

Projeto: {nome}
Tecnologias: {techs}

HOOK (tweet 1):
"Acabei de lançar {nome} e os resultados surpreenderam..."

THREAD:
1/ 🧵 Sobre {nome}

2/ O problema: [contexto]

3/ A solução: [approach técnico]

4/ Stack: {techs}

5/ Resultado: {destaque}

6/ 🔗 {url or 'Link no próximo tweet'}

Tom: {tom}
        """.strip()
    }
    
    template = templates.get(rede_social.lower(), templates["linkedin"])
    
    return f"{template}\n\n💡 Agora escreva o post completo seguindo esta estrutura!"


@skill(
    name="analisar_engajamento",
    description="Simula análise de engajamento para diferentes abordagens de post. Útil para A/B testing.",
)
def analisar_engajamento(tipo_conteudo: str, rede_social: str = "linkedin") -> str:
    """Simula métricas de engajamento."""
    _init_db()
    
    # Simulação simples baseada em tipo
    metricas = {
        "tutorial": {"alcance": "15-25k", "engajamento": "3-5%", "compartilhamentos": "Alto"},
        "case": {"alcance": "8-15k", "engajamento": "4-6%", "compartilhamentos": "Médio"},
        "dica_rapida": {"alcance": "20-40k", "engajamento": "2-3%", "compartilhamentos": "Alto"},
        " Behind_the_scenes": {"alcance": "5-10k", "engajamento": "5-8%", "compartilhamentos": "Baixo"},
        "meme_tecnico": {"alcance": "30-50k", "engajamento": "8-12%", "compartilhamentos": "Muito Alto"},
    }
    
    m = metricas.get(tipo_conteudo.lower(), metricas["tutorial"])
    
    lines = [
        f"📊 ANÁLISE DE ENGAJAMENTO (simulada)",
        f"",
        f"Tipo: {tipo_conteudo}",
        f"Rede: {rede_social}",
        f"",
        f"📈 Métricas estimadas:",
        f"  Alcance: {m['alcance']} pessoas",
        f"  Taxa de engajamento: {m['engajamento']}",
        f"  Compartilhamentos: {m['compartilhamentos']}",
        f"",
        f"💡 Recomendação:",
    ]
    
    if tipo_conteudo.lower() == "tutorial":
        lines.append("  Ótimo para posicionamento como especialista. Use CTAs fortes.")
    elif tipo_conteudo.lower() == "meme_tecnico":
        lines.append("  Alto viral potential mas menor conversão. Bom para awareness.")
    else:
        lines.append("  Balanced approach. Considere testar variações.")
    
    return "\n".join(lines)


def popular_portfolio_demo():
    """Popula banco com dados de demonstração."""
    _init_db()
    
    projetos = [
        (
            "Agent Base",
            "Harness Python para criação de agentes LLM com memória e skills",
            "Python, SQLite, Groq, Pydantic",
            "AI Tools",
            "Sistema modular que suporta tanto skills Python quanto Markdown (SKILL.md)",
            "https://github.com/renato/agent-base",
            "https://github.com/renato/agent-base",
            "Reduziu tempo de prototipagem de agentes em 70%"
        ),
        (
            "E-commerce Analytics",
            "Dashboard de analytics em tempo real para e-commerce",
            "React, Node.js, PostgreSQL, Redis",
            "Full Stack",
            "Processa 10M+ eventos/dia com latência <100ms",
            "https://demo-analytics.renato.dev",
            "https://github.com/renato/ecommerce-analytics",
            "Aumentou conversão em 23% para clientes"
        ),
        (
            "WhatsApp Automation",
            "Sistema de atendimento automatizado via WhatsApp Business",
            "Python, Evolution API, PostgreSQL, RabbitMQ",
            "Automation",
            "Atende 500+ conversas simultâneas com NLP",
            None,
            "https://github.com/renato/whatsapp-bot",
            "Reduziu tempo de resposta de 2h para 30s"
        ),
        (
            "Smart Inventory",
            "Sistema de estoque inteligente com alertas proativos",
            "Python, SQLite, LLM",
            "AI Tools",
            "Predição de ruptura com 94% de precisão",
            None,
            "https://github.com/renato/smart-inventory",
            "Reduziu perdas por vencimento em 45%"
        ),
        (
            "API Gateway",
            "Gateway com rate limiting, auth e caching",
            "Go, Redis, Docker, Kubernetes",
            "Backend",
            "5000 req/s com 99.9% uptime",
            "https://api.renato.dev/docs",
            "https://github.com/renato/api-gateway",
            "Processa 2B+ requests/mês"
        ),
    ]
    
    with sqlite3.connect(str(DB_PATH)) as conn:
        for nome, desc, techs, cat, destaque, url_demo, github, impacto in projetos:
            conn.execute(
                """
                INSERT OR REPLACE INTO projetos 
                (nome, descricao, tecnologias, categoria, destaque, url_demo, url_github, data_criacao, impacto)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (nome, desc, techs, cat, destaque, url_demo, github, datetime.now().isoformat(), impacto)
            )
        conn.commit()
    
    print(f"✅ {len(projetos)} projetos adicionados ao portfólio")


if __name__ == "__main__":
    popular_portfolio_demo()
    print("\n🚀 Portfólio populado! Execute:")
    print("   agent-base run .")
'''
    
    (skills_dir / "portfolio.py").write_text(portfolio_py)
    print("✅ skills/portfolio.py criado")
    
    # 5. Cria README.md
    readme = '''# 🚀 Portfolio Agent

Agente de social media para divulgar seu trabalho como desenvolvedor.

## 🎯 O que faz

- 📂 **Consulta portfólio** em SQLite (projetos reais)
- 📝 **Gera posts** para LinkedIn/Twitter
- 📊 **Analisa engajamento** simulado
- 🧠 **Lembra preferências** (memória long-term)

## 🚀 Quick Start

### 1. Ative o ambiente

```bash
source .venv/bin/activate
```

### 2. Popule o portfólio

```bash
cd skills
python portfolio.py
```

### 3. Execute o agente

```bash
agent-base run .
```

## 💬 Exemplos de uso

```
> Liste meus projetos
📂 MEU PORTFÓLIO:
【AI Tools】
  1. Agent Base (Python, SQLite, Groq)
  2. Smart Inventory (Python, SQLite, LLM)
【Full Stack】
  3. E-commerce Analytics (React, Node.js...)

> Mostre detalhes do projeto 1
📦 Agent Base
   Tecnologias: Python, SQLite, Groq, Pydantic
   Destaque: Sistema modular com SKILL.md...

> Crie um post LinkedIn sobre o projeto 1
📝 ESTRUTURA DE POST PARA LINKEDIN...

> Analise engajamento para tutorial
📊 ANÁLISE DE ENGAJAMENTO...
```

## 📁 Estrutura

```
portfolio_agent/
├── agent.yaml              # Configuração
├── portfolio.db            # SQLite (gitignored)
├── skills/
│   └── portfolio.py       # Skills + setup
└── README.md
```

## 🎬 Para Gravar Vídeo

**Roteiro sugerido (3 minutos):**

1. **Apresentação** (30s)
   - "Vou mostrar meu agente de social media"

2. **Demo portfólio** (60s)
   - Liste projetos
   - Mostre detalhes de 1 projeto
   - Destaque as tecnologias

3. **Criação de post** (90s)
   - "Crie post LinkedIn sobre projeto X"
   - Mostre estrutura gerada
   - Complete com conteúdo criativo

4. **Análise** (30s)
   - Analise engajamento
   - Mostre métricas simuladas

5. **Call to action** (10s)
   - "Link no GitHub"

---

Criado com [agent-base](https://github.com/renato/agent-base)
'''
    
    (project_dir / "README.md").write_text(readme)
    print("✅ README.md criado")
    
    # 6. Cria requirements.txt
    req = '''# Portfolio Agent Requirements
agent-base
'''
    (project_dir / "requirements.txt").write_text(req)
    print("✅ requirements.txt criado")
    
    # 7. Cria .gitignore
    gitignore = '''# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
.env
.venv/

# Database
*.db
*.sqlite
*.sqlite3

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db
'''
    (project_dir / ".gitignore").write_text(gitignore)
    print("✅ .gitignore criado")
    
    # 8. Script de instalação rápida
    install_script = f'''#!/bin/bash
# Instalação rápida do portfolio_agent

echo "🔧 Instalando portfolio_agent..."

# Ativa venv
source .venv/bin/activate

# Instala agent-base do diretório local
pip install {agent_base_dir}

# Popula banco de dados
cd skills && python portfolio.py && cd ..

echo "✅ Instalação completa!"
echo "🚀 Execute: agent-base run ."
'''
    
    (project_dir / "install.sh").write_text(install_script)
    os.chmod(project_dir / "install.sh", 0o755)
    print("✅ install.sh criado")
    
    print()
    print("=" * 60)
    print("✨ PROJETO CRIADO COM SUCESSO!")
    print("=" * 60)
    print()
    print(f"📍 Local: {project_dir}")
    print()
    print("PRÓXIMOS PASSOS:")
    print()
    print("1. Instale o agent-base:")
    print(f"   cd {project_dir}")
    print(f"   source .venv/bin/activate")
    print(f"   pip install {agent_base_dir}")
    print()
    print("2. Popule o portfólio:")
    print("   cd skills && python portfolio.py")
    print()
    print("3. Execute:")
    print("   agent-base run .")
    print()
    print("🎬 PRONTO PARA GRAVAR VÍDEO!")
    print()
    return project_dir


if __name__ == "__main__":
    project_path = create_portfolio_agent()
    sys.exit(0)
