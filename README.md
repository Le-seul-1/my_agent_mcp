# Agent de recherche web (ADK + Firecrawl)

Un agent de recherche web construit avec **Google Agent Development Kit (ADK) 2.15**.
Il coordonne deux sous-agents : l'un cherche et scrape le web via **Firecrawl** (MCP),
l'autre rédige le briefing final.

---

## 1. Architecture

```text
                    ┌──────────────────────────────┐
                    │   web_research_coordinator   │
                    │        (root_agent)          │
                    │  - comprend la demande       │
                    │  - délègue, ne répond pas    │
                    │    de mémoire                │
                    └──────────────┬───────────────┘
                                   │ transfer_to_agent
                 ┌─────────────────┴─────────────────┐
                 ▼                                   ▼
    ┌────────────────────────┐          ┌────────────────────────┐
    │     research_agent     │          │     summary_agent      │
    │ - firecrawl_search     │          │ - rédige le briefing   │
    │ - firecrawl_scrape     │          │ - structure la sortie  │
    │ - analyse les sources  │          │ - cite les URLs        │
    └───────────┬────────────┘          └────────────────────────┘
                │ MCP (stdio via npx)
                ▼
    ┌────────────────────────┐
    │   Serveur firecrawl-mcp│
    │   (npx firecrawl-mcp)  │
    └────────────────────────┘
```

### Les trois agents

| Agent | Fichier | Rôle | Outils |
|---|---|---|---|
| `web_research_coordinator` | `root_agent.yaml` | Reçoit la demande, décide à qui la confier, assemble le résultat final | Aucun (il délègue) |
| `research_agent` | `research_agent.yaml` | Cherche sur le web, scrape les pages, extrait les faits et les sources | Firecrawl (MCP) |
| `summary_agent` | `summary_agent.yaml` | Transforme les résultats bruts en briefing structuré | Aucun |

> **Point clé :** le coordinateur n'a pas accès à Firecrawl. Seul `research_agent`
> possède le toolset MCP. C'est pour cela qu'il faut lui demander explicitement
> de déléguer la recherche.

---

## 2. Flux d'une requête

1. L'utilisateur envoie une demande (ex. « les actus IA de cette semaine »).
2. Le coordinateur détecte que c'est une demande de recherche et transfère au
   `research_agent` via `transfer_to_agent`.
3. Le `research_agent` :
   - appelle `firecrawl_search` pour trouver des résultats ;
   - appelle `firecrawl_scrape` sur les 2-3 URLs les plus pertinentes ;
   - renvoie une analyse structurée avec les URLs sources.

> **Important — comportement réel d'ADK :** avec `sub_agents`, un transfert
> donne la main au sous-agent **pour le reste du tour**. Le coordinateur ne
> reprend pas la main ensuite, donc il n'enchaîne **pas** automatiquement vers
> `summary_agent`. En pratique, la réponse affichée provient du `research_agent`.
>
> Pour obtenir la synthèse :
> - soit demander explicitement dans un second message (« résume maintenant ces
>   résultats »), ce qui peut transférer au `summary_agent` ;
> - soit restructurer l'orchestration (voir § 10).

Les instructions des YAML imposent ces règles :

- ne jamais répondre de mémoire sur un sujet factuel ;
- toujours utiliser Firecrawl pour une recherche ;
- toujours citer les URLs ;
- terminer par une synthèse quand la demande le précise.

> Les instructions disent au coordinateur de déléguer la synthèse au
> `summary_agent`, mais ADK ne permet pas ce retour de main avec un simple
> `sub_agents`. C'est une limite d'architecture, pas un bug de configuration.

---

## 3. Structure du projet

```text
my_agent_mcp/
├── root_agent.yaml       # agent coordinateur (point d'entrée)
├── research_agent.yaml   # agent de recherche + scraping
├── summary_agent.yaml    # agent de synthèse
├── mcp_tools.py          # construction du toolset Firecrawl (MCP)
├── .env                  # clés API (non versionné)
└── .adk/                 # sessions locales (non versionné)
```

### Pourquoi `mcp_tools.py` ?

Le serveur Firecrawl est lancé localement par `npx` et a besoin de la variable
`FIRECRAWL_API_KEY`. Or, dans ADK 2.x :

- les configs YAML **n'interpolent pas** les variables d'environnement ;
- les serveurs MCP **stdio** déclarés en YAML sont bloqués par défaut (sécurité).

Le toolset est donc construit en Python, où `os.environ` est accessible, puis
référencé depuis le YAML :

```yaml
tools:
  - name: mcp_tools.firecrawl_toolset
```

---

## 4. Prérequis

- Python 3.10+ (testé avec 3.14)
- Node.js + `npx` (pour lancer `firecrawl-mcp`)
- Un venv avec ADK et le support MCP :

```bash
python -m venv .venv
source .venv/bin/activate
pip install "google-adk[mcp]"
```

> Sans l'extra `[mcp]`, le chargement échoue avec
> `ModuleNotFoundError: No module named 'mcp'`.

---

## 5. Configuration

Créer un fichier `.env` à la racine de l'agent :

```env
GOOGLE_GENAI_USE_ENTERPRISE=true
GOOGLE_API_KEY=ta_cle_google
FIRECRAWL_API_KEY=ta_cle_firecrawl
```

ADK charge automatiquement le `.env` du dossier de l'agent au démarrage.

---

## 6. Lancer l'agent

Depuis le dossier **parent** de `my_agent_mcp` :

```bash
adk web
```

Puis ouvrir <http://127.0.0.1:8000> et sélectionner `my_agent_mcp`.

En ligne de commande :

```bash
cd my_agent_mcp
adk run .
```

> Le nom du dossier doit être un identifiant Python valide (lettres, chiffres,
> `_`). Un dossier comme `mon-agent-adk1` (avec un tiret) ne peut pas être chargé
> directement : il faut se placer dans le sous-dossier de l'agent.

---

## 7. Exemples de prompts

**Recherche simple :**

```text
Cherche les actualités de cette semaine sur les agents IA et donne-moi un
briefing court avec les liens.
```

**Prompt qui force l'usage des outils :**

```text
Utilise obligatoirement le research_agent avec firecrawl_search pour trouver
les 5 actualités les plus récentes sur les agents IA. Ensuite, utilise
firecrawl_scrape sur les 3 URLs les plus pertinentes. Enfin, transmets les
résultats au summary_agent pour un briefing avec les sources.
Ne réponds pas de mémoire : chaque information doit venir de Firecrawl.
```

**Scraper une URL précise :**

```text
Scrape et analyse https://example.com, puis résume les points clés.
```

---

## 8. Outils Firecrawl disponibles

Les principaux :

| Outil | Usage |
|---|---|
| `firecrawl_search` | Recherche web |
| `firecrawl_scrape` | Récupère le contenu d'une page |
| `firecrawl_map` | Liste les URLs d'un site |
| `firecrawl_crawl` | Crawle un site entier |
| `firecrawl_check_crawl_status` | Suit l'état d'un crawl |
| `firecrawl_agent` | Agent de recherche autonome Firecrawl |

D'autres outils spécialisés existent (monitoring, research, etc.). Le LLM choisit
ceux qui sont utiles : on ne peut pas lui imposer d'appeler « tous » les outils.

---

## 9. Dépannage

### `ModuleNotFoundError: No module named 'mcp'`

```bash
pip install "google-adk[mcp]"
```

### `Extra inputs are not permitted` sur `env`

`env` doit être **dans** `stdio_server_params`, pas à côté. C'est justement pour
éviter ce problème que le toolset est construit dans `mcp_tools.py`.

### `Stdio MCP servers are not allowed in agent configs`

ADK bloque les serveurs stdio déclarés en YAML. Solutions :

- construire le toolset en Python (solution retenue ici) ;
- ou définir `ADK_ALLOW_CONFIG_STDIO_MCP_SERVERS=1` **uniquement** si toutes les
  configs sont de confiance.

### L'agent répond sans utiliser Firecrawl

- Vérifier que le message demande explicitement une recherche ;
- nommer `research_agent` et les outils dans le prompt ;
- vérifier les instructions des YAML (règles « MANDATORY WORKFLOW ») ;
- consulter l'onglet **Events / Traces** dans `adk web` pour voir les appels
  d'outils réellement effectués.

### `ValueError: Invalid agent name`

Le dossier de l'agent contient un caractère interdit (tiret, espace…). Se placer
dans un dossier au nom valide ou le renommer.

---

## 10. Limites connues

- **Pas d'enchaînement automatique recherche → synthèse.** Avec `sub_agents`,
  le coordinateur transfère la main et ne la récupère pas. Pour un vrai pipeline,
  deux options :
  - `SequentialAgent` : exécute `research_agent` puis `summary_agent` dans
    l'ordre, à chaque requête (mais sans choix dynamique) ;
  - `AgentTool` : exposer les sous-agents comme des outils pour que le
    coordinateur les appelle et récupère leur résultat avant de continuer.
- Le modèle peut encore parfois répondre directement malgré les instructions :
  les règles réduisent le risque, elles ne le suppriment pas à 100 %.
- Chaque recherche consomme des crédits Firecrawl.
- `npx` peut mettre plusieurs secondes à démarrer le serveur MCP (timeout réglé
  à 60 s dans `mcp_tools.py`).
- Les clés API ne doivent jamais être commitées (`.env` est dans `.gitignore`).
