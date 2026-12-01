# Arquitetura do Sistema ProtegEla

O **ProtegEla** é uma plataforma colaborativa voltada à segurança de mulheres em deslocamentos urbanos, com foco inicial na cidade de São Paulo.

Este documento formaliza as decisões arquiteturais, a separação de responsabilidades e as diretrizes estruturais do projeto. As decisões pontuais (ADRs) e o status dos requisitos estão em [estado_atual.md](estado_atual.md).

---

## 1. Visão Geral da Arquitetura

O sistema adota o padrão **Cliente-Servidor**, estruturado em um **Monorepo** para facilitar o compartilhamento de tipos, documentação e contratos, mantendo o **Back-end como um Monólito Modular** em que cada módulo é organizado em **camadas** (apresentação, negócio e dados — ver seção 2).

```mermaid
graph TD
    subgraph Clientes ["Cliente Front-end (mesmo código)"]
        Mobile["apps/mobile — Android/iOS (Expo / React Native)"]
        Web["apps/mobile — Web (react-native-web)"]
    end

    subgraph BackendGateway ["Camada de Exposição HTTP (FastAPI)"]
        API["FastAPI /api/v1 (Routers, Schemas Pydantic, CORS, erros RFC 7807)"]
    end

    subgraph Modulos ["Monólito Modular (backend/src/modules)"]
        direction TB
        Routers["router.py + schemas.py"]
        Services["service.py"]
        Clients["clients.py / adapters.py"]
        Models["models.py"]
        Routers --> Services
        Services --> Models
        Services --> Clients
    end

    subgraph Dados ["Persistência"]
        DB[(PostgreSQL + PostGIS Local)]
        SSP["backend/data — CSV SSP-SP e GeoJSON do município"]
    end

    subgraph Externos ["Serviços Externos"]
        OSM["Overpass API (OpenStreetMap)"]
        ORS["OpenRouteService (rotas a pé)"]
        Pelias["ORS Pelias (autocomplete de endereços)"]
        Nominatim["Nominatim (OSM)"]
        SMTP["Servidor SMTP (recuperação de senha)"]
    end

    Mobile -->|HTTPS / JSON / JWT| API
    Web -->|HTTPS / JSON / JWT| API
    Mobile -.->|busca de endereço direta / fallback| Nominatim
    Web -.->|busca de endereço direta / fallback| Nominatim
    API --> Routers
    Models --> DB
    SSP -.->|import_ssp.py| DB
    Clients -.-> OSM
    Clients -.-> ORS
    Clients -.-> Pelias
    Services -.-> SMTP
```

> O cliente chama o Nominatim **diretamente**, sem passar pelo backend (ver seção 3.3).

---

## 2. Organização do Back-end (FastAPI Monolítico Modular)

O back-end é estruturado dentro de `backend/src/` com base em **Módulos Verticais Diretos**. O ponto de entrada é `src/main.py`, que registra o roteador agregador `src/api/v1/api_router.py` sob o prefixo `/api/v1`.

Cada módulo segue uma **arquitetura em camadas**, em que cada camada só depende da camada abaixo:

| Camada | Arquivos | Responsabilidade |
| :--- | :--- | :--- |
| **Apresentação** | `router.py` + `schemas.py` | Recebe a requisição HTTP, valida os dados (Pydantic) e devolve a resposta. |
| **Negócio** | `service.py` (+ `clients.py`) | Regras de negócio, cálculos, consultas ao banco via sessão do SQLAlchemy e chamadas a APIs externas. |
| **Dados** | `models.py` | Definição das tabelas (ORM SQLAlchemy) no PostgreSQL/PostGIS, usadas pelo `service.py`. |

O núcleo compartilhado (`src/core/`, seção 2.4) é usado por todas as camadas.

### 2.1. Estrutura Padrão por Módulo (`backend/src/modules/<modulo>/`)

Arquivos presentes em todos ou na maioria dos módulos:
- **`router.py`**: Endpoints do FastAPI (`APIRouter`), injeção de dependências e códigos de status HTTP. Nenhum router acessa o banco diretamente.
- **`schemas.py`**: Modelos Pydantic de entrada e saída da API.
- **`service.py`**: Regras de negócio, cálculos de risco e orquestração de chamadas externas.
- **`models.py`**: Tabelas e relacionamentos ORM do SQLAlchemy herdados de `Base`.
- **`README.md`**: Requisitos funcionais associados ao módulo e instruções específicas.

Arquivos opcionais, quando o módulo precisa:
- **`clients.py`**: Cliente HTTP para APIs externas (`addresses`, `routes`, `support_locations`).
- **`adapters.py`**: Conversão do formato externo para o formato interno (`support_locations`).
- **`dependencies.py`**: Dependências FastAPI reutilizáveis, como `get_current_author` (`auth`).
- **`email.py`**: Envio de e-mail via SMTP (`auth`).
- **`contracts.py` / `public.py`**: contratos de aplicação e operações consumidas por outros módulos, quando necessários.
- **Scripts executáveis**: `risk_zones/import_ssp.py`, `risk_zones/extract_ssp_csv.py` e `history/cleanup.py`.

> Inconsistências atuais:
> - `users` e `emergency` ainda declaram seus schemas Pydantic dentro do `router.py`; os demais módulos já usam `schemas.py`.
> - `addresses` e `history` não possuem `README.md`.
> - Os `models.py` de `emergency`, `notifications`, `routes` e `support_locations` não declaram tabelas; contêm apenas descrições de responsabilidades futuras.

### 2.2. Módulos de Negócio

| Módulo | Responsabilidade | Requisitos Relacionados |
| :--- | :--- | :--- |
| **`auth`** | Cadastro, login JWT (access + refresh), recuperação de senha por e-mail e limite de tentativas de login. | RF01, RF02, RF03, RF16, RN08 |
| **`users`** | Perfil, preferências, atividade da usuária e contatos de emergência criptografados. | RF01, RF04, RF17, RNF06, RNF07 |
| **`reports`** | Criação, edição, confirmação e denúncia de incidentes (assédio, furto, iluminação, violência). | RF06, RF07, RF09, RN05, RN06 |
| **`comments`** | Comentários e respostas encadeadas nos relatos de perigo. | RF07, RF08 |
| **`risk_zones`** | Agrupamento espacial (raio 20 m via `ST_DWithin`), pontuação de risco, amortização temporal e importação dos dados oficiais da SSP-SP. | RF06, RN01, RN02, RN03, RN05 |
| **`routes`** | Rotas de pedestres candidatas via OpenRouteService, avaliadas quanto à exposição ao risco (`risk_zones` + vias do Overpass). | RF15, RN04, RN07, RNF10 |
| **`addresses`** | Sugestões de endereço (autocomplete) via ORS Pelias. | RF09, RF15 |
| **`history`** | Histórico privado de pesquisas selecionadas e resumos de rotas, cifrado e com retenção limitada (30 dias, até 100 itens). | RF04, RNF07 |
| **`emergency`** | Lista de telefones úteis (180, 190) e alvo de ligação do botão de pânico (contato principal). | RF10, RF14, RNF09 |
| **`support_locations`** | Delegacias próximas via Overpass API (OSM), com fallback entre espelhos e distância por Haversine. | RF12, RNF10 |
| **`notifications`** | **Placeholder**: possui apenas `GET /notifications/status`. O alerta de proximidade (RF13) é uma pendência futura (ver [estado_atual.md](estado_atual.md)). | RF13 |
| **`safety_guides`** | Orientações e dicas de segurança em textos educativos por tópico. | RF11 |

> Os códigos de requisito seguem a numeração do Product Backlog Detalhado do [doc_inicial.md](doc_inicial.md).

### 2.3. Fronteiras e Dependências entre Módulos

Regras normativas do [ADR 07](estado_atual.md#adr-07-fronteiras-entre-modulos-e-contratos-de-aplicacao):

- `contracts.py` contém valores, enums e DTOs de aplicação. Pode usar Pydantic,
  mas não importa FastAPI, ORM, routers, schemas HTTP ou implementação de serviços.
- `schemas.py` adapta os contratos para HTTP. Pode depender de contratos de
  aplicação; serviços, clientes e adapters não dependem de `schemas.py`.
- Imports entre módulos de negócio são permitidos apenas por `public.py` ou
  `contracts.py`. `models.py` pertence ao módulo proprietário e não é sua API pública.
- Operações públicas de escrita executam mudanças nas tabelas do próprio módulo.
  A limpeza entre módulos é coordenada em `src/application/`, com a mesma sessão
  e um único commit final. Helpers de limpeza não fazem commit nem rollback.
- A composição da identidade HTTP fica em `src/api/dependencies.py`: combina
  validação do token de `auth` com existência da conta pela API pública de `users`.
  Não há dependência de `users` em `auth`.
- Routers compõem dependências e chamam serviços/casos de uso, sem consultar o banco.
- O grafo de dependências entre módulos deve permanecer sem ciclos.

```mermaid
graph LR
    auth -->|public| users
    comments -->|public| reports
    comments -->|public| users
    emergency -->|public| users
    history -->|public, lock da conta| users
    routes -->|public| risk_zones
```

`src/application/accounts.py` coordena a exclusão da conta por operações públicas;
`src/application/reports.py` fornece a limpeza de comentários ao serviço de relatos.
Isso evita dependências circulares sem fragmentar as transações. A API pública
não é uma reexportação de modelos ORM. Credenciais de conta são uma projeção
restrita em memória, usada por autenticação e nunca devolvida pela API HTTP.

Exceções explícitas de leitura (não autorizam escrita em tabelas alheias):

| Local | Acesso permitido | Motivo e restrição |
| --- | --- | --- |
| `application/activity.py` | ORM de `reports` e `comments` | Read model agregado: manter página/contagem no mesmo statement e snapshot, sem N+1. Não realiza escritas. |
| `risk_zones/service.py` | SQL de leitura de `reports` e `report_interactions` | Agrupamento PostGIS e snapshot espacial de risco. Não altera tabelas de relatos; mudanças nessa projeção exigem regressão conjunta. |

`users.public.author_directory()` oferece uma projeção SQL de leitura de id/username
para o join de apresentação de comentários, sem expor a classe ORM `User`.
Scripts Alembic continuam importando modelos para registrar metadados.

As regras de imports, ausência de ciclos e separação de contratos são verificadas
em `backend/tests/unit/test_architecture_boundaries.py`. Consultas SQL agregadas
continuam cobertas por testes com PostgreSQL/PostGIS. Não se exige arquitetura
hexagonal completa ou substituição do ORM em todo serviço.

### 2.4. Núcleo Compartilhado (`backend/src/core/`)

- `config.py`: Variáveis de ambiente com Pydantic Settings (banco, JWT, SMTP, chaves de criptografia, URLs e limites das APIs externas).
- `database.py`: Engine assíncrona do SQLAlchemy (`asyncpg`, `hide_parameters=True`), session factory e dependência `get_db_session`.
- `exceptions.py`: Exceções de negócio e manipuladores de erro retornando o envelope RFC 7807.
- `pagination.py`: Contrato comum de paginação (`PageMeta`) e validação (`validate_pagination`: `page ≥ 1`, `page_size` entre 1 e 100), usados por `comments`, `history`, `risk_zones` e `users`.
- `security.py`:
  - Validação de senha forte (RN08) e hash Argon2id (com bcrypt aceito como legado).
  - Emissão e validação de JWT (HS256).
  - Criptografia Fernet de campos sensíveis (`FIELD_ENCRYPTION_KEY`, RNF06).
  - Hash de busca HMAC (`compute_lookup_hash`, `FIELD_LOOKUP_KEY`) para localizar registros cifrados, como o e-mail no login, sem decifrar a base.

### 2.5. Integrações Externas

| Integração | Cliente | Uso |
| :--- | :--- | :--- |
| Overpass (OSM) | `support_locations/clients.py` (`OverpassClient`) | Delegacias próximas, com fallback entre espelhos públicos. |
| Overpass (OSM) | `routes/clients.py` (`OverpassRoadClient`) | Vias na área da rota, usadas na avaliação de risco. |
| OpenRouteService | `routes/clients.py` (`OpenRouteServiceClient`) | Rotas a pé alternativas. |
| ORS Pelias | `addresses/clients.py` (`OpenRouteServiceGeocodingClient`) | Autocomplete de endereços. |
| SMTP | `auth/email.py` | E-mail de recuperação de senha. |

Os clientes são instanciados nos routers (via `Depends`) e injetados nos services, o que permite substituí-los nos testes.

### 2.6. Processos Fora da API

- **Importação SSP-SP**: `risk_zones/import_ssp.py` carrega `backend/data/ssp_sp_2026.csv` na tabela `ssp_safety_records`. Metodologia em [ssp_data_methodology.md](ssp_data_methodology.md).
- **Limpeza do histórico**: `python -m src.modules.history.cleanup` deve ser agendado diariamente na implantação (RNF07).

### 2.7. Rate Limiting

- **Login**: persistido no banco (`login_attempts`).
- **Cálculo de rotas e sugestões de endereço**: janela deslizante **em memória** (`deque`) em `routes/service.py` e `addresses/service.py`, configurada por `ROUTE_REQUESTS_PER_MINUTE` e `ADDRESS_SEARCH_REQUESTS_PER_MINUTE`. O limite vale por processo; com múltiplos workers deixa de ser global.

---

## 3. Organização do Front-end (`apps/mobile`)

O aplicativo é construído em **React Native com Expo (SDK 54)** utilizando **Expo Router**, e o mesmo código é publicado para **Android, iOS e Web** (`react-native-web`).

### 3.1. Estrutura de Pastas

- `app/`: Telas (rotas do Expo Router): `index` (mapa), `login`, `register`, `settings`, `history`, `emergency`, `telefones`, `delegacias`, `orientacoes`, além de `_layout.tsx` e `+html.tsx` (web). Há também `relatos-teste.tsx`, uma tela de demonstração que usa `features/reports/ReportsMapDemoScreen.tsx`.
- `src/components/`: Componentes visuais reutilizáveis (`ui/` e `feedback/RiskBadge.tsx`).
- `src/features/`: Lógica de negócio no cliente, organizada por domínio:
  - `auth/`: `AuthContext` (sessão e tokens).
  - `map/`: `RiskMap`, HTML do Leaflet e `useCurrentLocation`.
  - `reports/`: criação e detalhes de relatos e `useHomeReports`.
  - `routes/`: planejamento, opções de rota, navegação ativa e tarefa em background.
  - `shared/`: hooks genéricos de carregamento (`useApiResource`, `useScreenData`), atualmente sem uso nas telas.
  - `emergency/` e `profile/`: contêm apenas README; a lógica está nas telas de `app/`.
- `src/services/api/`: Cliente Axios centralizado (`client.ts`) e funções por domínio (`auth`, `users`, `reports`, `riskZones`, `routes`, `addresses`, `supportLocations`, `catalogs`).
  - `contracts.ts` é **gerado do OpenAPI** (`scripts/generate_api_types.py`) e não valida respostas em runtime.
- `src/storage/`:
  - `secureStore.ts`: tokens.
  - `localStorage.ts`: dados locais, incluindo cache de locais de apoio (`@protegela:cached_support_locations`).
  - `mapCache.ts`: cache offline de locais de apoio (`@protegela:cache:support_locations`) e relatos no `AsyncStorage`.
  - Há duas chaves de cache para locais de apoio; o ideal é unificá-las.
- `src/hooks/`: Hooks globais (`useNetworkStatus`).
- `src/types/`: Tipos de domínio do cliente.
- `src/theme/`: Tokens de cores com alto contraste (RNF08), tipografia, espaçamentos e `ThemeContext` (tema claro/escuro).

### 3.2. Fluxo de Dependências

```
app/ (telas) → src/features/ (hooks e componentes de domínio) → src/services/api/ → client.ts (Axios)
                                                              ↘ src/storage/
```

> Estado atual: várias telas (`index`, `history`, `login`, `settings`, `emergency`, `delegacias`) importam `src/services/api/` diretamente, sem passar por hooks de `features/`. A tela `app/index.tsx` concentra boa parte da lógica do mapa (cerca de 2.100 linhas).

### 3.3. Busca de Endereços

Existem dois caminhos:
- `src/services/api/addresses.ts`: chama `GET /api/v1/addresses/suggestions` e usa o Nominatim como fallback.
- `src/features/reports/addressSearch.ts`: chama o Nominatim diretamente com `fetch`.

### 3.4. Mapa e Execução em Segundo Plano

- O mapa é renderizado com **Leaflet dentro de uma WebView** (`features/map/components/leafletWebViewHtml.ts`), com Leaflet carregado via CDN (unpkg) e provedores de tiles selecionáveis por estilo de mapa. Não usa `react-native-maps`.
- A navegação ativa usa `expo-task-manager` e `expo-notifications` (`features/routes/services/backgroundNavigation.ts`) para acompanhar a localização e notificar a usuária em segundo plano.

---

## 4. Autenticação e Identificação do Cliente

- **JWT**: access token (60 min) e refresh token (7 dias), emitidos pelo módulo `auth`.
- **Armazenamento dos tokens**: `expo-secure-store` no Android/iOS; `localStorage` do navegador na versão web.
  > Risco conhecido: no `localStorage`, os tokens ficam acessíveis a qualquer script da página e expostos em caso de XSS. Se a versão web for usada em produção, a forma de armazenamento deve ser revista (por exemplo, cookie `httpOnly`).
- **Interceptor Axios** (`client.ts`): anexa o token e o header `X-Device-Id` a cada requisição.
- **Acesso sem login**: um `device_id` é gerado e persistido localmente (`@protegela:device_id`) e usado para identificar o dispositivo e para controle de abuso (RN06).

---

## 5. Persistência de Dados e Suporte Geoespacial

- **PostgreSQL Local**: executado localmente por cada integrante na porta `5432` (o projeto não usa Docker; ver [local_setup.md](local_setup.md)).
- **Extensão PostGIS**: ativada no banco `protegela_db` para cálculos espaciais (`ST_DWithin`, `ST_Distance`) com o tipo `geography` (distâncias em metros).
- **Migrações com Alembic**: alterações de schema rastreáveis em `backend/alembic/versions/`.
- **Tabelas principais**:

| Tabela | Módulo |
| :--- | :--- |
| `users`, `emergency_contacts` | `users` |
| `login_attempts`, `password_reset_tokens` | `auth` |
| `reports`, `report_interactions` | `reports` |
| `comments` | `comments` |
| `ssp_safety_records` | `risk_zones` |
| `history_entries` | `history` |
| `safety_guides` | `safety_guides` |

---

## 6. Qualidade e Testes

- **Backend**: testes unitários (`backend/tests/unit/`) para services, schemas e utilitários, e de integração (`backend/tests/integration/`) para endpoints e migrações, com PostgreSQL/PostGIS real.
- **Frontend**: testes Jest para serviços de API, storage e utilitários de features (`__tests__/` junto ao código).
- Métricas de qualidade do backend (cobertura, complexidade, duplicação) e o relatório da refatoração estão na pasta `qualidade_backend/` (resumo em [relatorio_final.txt](qualidade_backend/relatorio_final.txt)).
- Planejamento e resultados de testes: [plano_de_testes.md](plano_de_testes.md), [plano_de_testes.txt](plano_de_testes.txt) e [relatorio_de_testes.txt](relatorio_de_testes.txt).

---

## 7. Documentos Relacionados

- [api_contracts.md](api_contracts.md): contratos de rotas e payloads.
- [security_and_privacy.md](security_and_privacy.md): segurança e LGPD.
- [ssp_data_methodology.md](ssp_data_methodology.md): uso dos dados da SSP-SP.
- [local_setup.md](local_setup.md): ambiente de desenvolvimento.
- [web_strategy.md](web_strategy.md): estratégia da versão web.
- [plano_rotas_e_historico.md](plano_rotas_e_historico.md): planejamento de rotas e histórico.
- [contributing.md](contributing.md): fluxo de contribuição da equipe.
- [estado_atual.md](estado_atual.md): status dos requisitos e ADRs.
