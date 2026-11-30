# Estado Atual do Sistema ProtegEla e Decisões de Arquitetura

Este documento formaliza o status atual do projeto **ProtegEla**, o progresso em relação aos requisitos do sistema ([doc_inicial.md](doc_inicial.md)), o mapeamento das branches ativas no repositório e as principais decisões técnicas tomadas pela equipe de desenvolvimento.

> **Última revisão:** 30/11/2026, com base na branch `develop` após os merges das PRs #71 (refatoração do backend) e #72 (`v.0.1`).

---

## 1. Visão Geral do Sistema e Ambiente

O **ProtegEla** é uma plataforma colaborativa voltada à segurança de mulheres em deslocamentos urbanos, com foco inicial na cidade de São Paulo.

### Tecnologias em Operação
- **Front-end**: React Native com Expo (SDK 54) e Expo Router, publicado para Android, iOS e Web (`react-native-web`). O mapa usa **Leaflet dentro de uma WebView**.
- **Back-end**: Python com FastAPI, estruturado como Monólito Modular (`router.py`, `schemas.py`, `service.py`, `models.py`). Detalhes em [architecture.md](architecture.md).
- **Banco de Dados**: PostgreSQL local nativo com extensão espacial PostGIS (sem Docker).
- **Serviços Externos**:
  - Overpass API (OSM): delegacias próximas e vias usadas na avaliação de risco das rotas.
  - OpenRouteService: rotas de pedestres; ORS Pelias: autocomplete de endereços.
  - Nominatim (OSM): busca de endereços chamada diretamente pelo cliente e fallback do autocomplete.
  - SMTP: e-mail de recuperação de senha.
- **Dados oficiais**: registros da SSP-SP importados para o banco ([ssp_data_methodology.md](ssp_data_methodology.md)).

---

## 2. Matriz de Requisitos e Status de Implementação

A numeração oficial dos requisitos é a do **Product Backlog Detalhado** do [doc_inicial.md](doc_inicial.md) (RF03 = acesso sem login; RF04 = histórico).

Legenda: ✅ Concluído · 🟡 Parcial · 🔜 Pendência futura · — Não se aplica

| Requisito | Descrição | Back-end | Front-end | Status Geral | Observações / Localização |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **RF01** | Cadastro de usuárias com contatos de emergência | ✅ | ✅ | **Concluído** | `auth` e `users`, com e-mail e telefones cifrados (Fernet). A tela [register.tsx](../apps/mobile/app/register.tsx) cadastra 1 contato; até 3 contatos são geridos em [settings.tsx](../apps/mobile/app/settings.tsx). |
| **RF02** | Login com e-mail e senha | ✅ | ✅ | **Concluído** | JWT (access + refresh) e limite de tentativas. Tela [login.tsx](../apps/mobile/app/login.tsx). |
| **RF03** | Acesso às funcionalidades principais sem login | ✅ | ✅ | **Concluído** | `device_id` gerado no aparelho e enviado no header `X-Device-Id`. O app abre no mapa com acesso ao login. |
| **RF04** | Histórico de pesquisas, rotas, relatos e comentários | ✅ | 🟡 | **Parcial** | Backend com `/users/me/activity`, `/users/me/search-history` e `/users/me/route-history`. A tela [history.tsx](../apps/mobile/app/history.tsx) lista e exclui relatos e comentários, mas **não usa o histórico de pesquisas e rotas** e não oferece edição. |
| **RF05** | Mapa interativo com a localização da usuária | — | ✅ | **Concluído** | [RiskMap.tsx](../apps/mobile/src/features/map/components/RiskMap.tsx) (Leaflet), com botão para recentralizar. |
| **RF06** | Marcadores de pontos de perigo (relatos + SSP-SP) | ✅ | ✅ | **Concluído** | `risk_zones` agrupa ocorrências em raio de 20 m (RN03) e combina relatos com dados da SSP-SP. |
| **RF07** | Modal com descrição, confirmação e denúncia | ✅ | ✅ | **Concluído** | [DangerPointDetailsModal.tsx](../apps/mobile/src/features/reports/components/DangerPointDetailsModal.tsx), com confirmação e denúncia de relatos. |
| **RF08** | Comentários e respostas em pontos de perigo | ✅ | 🟡 | **Parcial** | Backend completo (listar, criar, responder, editar, excluir). O app lista, cria e exclui, mas **não oferece edição de comentário**. |
| **RF09** | Registro de incidente por GPS, busca ou mapa | ✅ | ✅ | **Concluído** | [CreateReportBottomSheet.tsx](../apps/mobile/src/features/reports/components/CreateReportBottomSheet.tsx), com categoria, período e opção de anonimato. |
| **RF10** | Lista de telefones úteis | ✅ | 🟡 | **Parcial** | Endpoint `/emergency/useful-numbers` pronto. Na `develop`, [telefones.tsx](../apps/mobile/app/telefones.tsx) usa uma **lista fixa no código**; a integração está na branch `feat/integration/telefones-orientacoes`, ainda não mergeada. |
| **RF11** | Orientações e dicas de segurança | ✅ | 🟡 | **Parcial** | Endpoints `/safety-guides` prontos. Na `develop`, [orientacoes.tsx](../apps/mobile/app/orientacoes.tsx) usa **conteúdo fixo no código**; a integração está na mesma branch pendente do RF10. |
| **RF12** | Delegacias próximas no mapa e em lista | ✅ | ✅ | **Concluído** | `/support-locations/nearby` com fallback entre espelhos do Overpass e cache local. Tela [delegacias.tsx](../apps/mobile/app/delegacias.tsx). **Hospitais não são buscados**, apenas delegacias. |
| **RF13** | Alerta ao se aproximar de zona de risco | 🔜 | 🔜 | **Pendência futura** | Fora do escopo da versão atual (ver seção 6). O módulo `notifications` é apenas um placeholder (`GET /notifications/status`); a navegação em segundo plano do RF15 pode servir de base. |
| **RF14** | Botão de pânico com ligação ao contato principal | ✅ | ✅ | **Concluído** | [emergency.tsx](../apps/mobile/app/emergency.tsx) liga para o contato principal ou 190, com atalho na barra inferior. O endpoint `/emergency/call-target` existe, mas o app usa o contato vindo de `users`. **O envio de localização por WhatsApp** (ação secundária da lista de RFs) não foi implementado. |
| **RF15** | Rota segura e navegação | ✅ | 🟡 | **Parcial** | Backend `POST /routes/calculate` compara rotas candidatas quanto ao risco. App em `features/routes`: escolha de rotas, alerta de desvio acima de 30% (RN07), instruções passo a passo e notificação persistente em segundo plano. **Paradas intermediárias não foram implementadas.** |
| **RF16** | Recuperação de senha por e-mail | ✅ | ✅ | **Concluído** | Fluxo "Esqueci minha senha" em [login.tsx](../apps/mobile/app/login.tsx). O envio real por SMTP ainda não foi validado em ambiente externo. |
| **RF17** | Alteração de dados e preferências | ✅ | 🟡 | **Parcial** | [settings.tsx](../apps/mobile/app/settings.tsx) altera username, contatos de emergência e exclui a conta. A troca de tema fica na tela do mapa; **não há preferência de notificações**. |

---

## 3. Decisões Arquiteturais Registradas (ADRs)

### ADR 01: Otimização de Performance e Cota no Módulo de Locais de Apoio (RF12)
- **Problema**: O endpoint `GET /api/v1/support-locations/nearby` realizava uma consulta ao Overpass que retornava até 80 delegacias em São Paulo e, em seguida, disparava requisições sequenciais individuais ao OpenRouteService para calcular a distância a pé de cada uma. Isso consumia toda a cota da chave gratuita do ORS (limite de 40 requisições/minuto), disparando erros `429 Too Many Requests` e `503 Service Unavailable`, com latência de resposta superior a 25 segundos.
- **Decisão**: 
  1. O backend realiza **uma única requisição** ao Overpass, extraindo todas as delegacias no raio estipulado (5 km).
  2. A distância de cada ponto é calculada no próprio servidor utilizando a fórmula geodésica de **Haversine** (tempo de computação < 0.1ms, zero consumo de chamadas de API externa).
  3. A lista completa é devolvida ao frontend, que calcula/ordena dinamicamente em relação à posição da usuária e armazena em cache no `AsyncStorage`.
- **Resultado**: Latência reduzida de ~25s para ~1.5s; eliminação de erros 429; economia de 100% da cota de roteamento para o cálculo de rotas reais.
- **Atualização (PR #71)**: o cliente ORS legado que ficou sem uso em `support_locations` foi removido.

### ADR 02: Resiliência em Cascata para Overpass API (OpenStreetMap)
- **Problema**: O servidor público alemão padrão da Overpass (`overpass-api.de`) opera frequentemente no limite de capacidade, retornando erros `502 Gateway Timeout` ("All query workers are busy and request queue is full").
- **Decisão**: O cliente HTTP em [backend/src/modules/support_locations/clients.py](../backend/src/modules/support_locations/clients.py) implementou um mecanismo de **fallback transparente entre múltiplos espelhos públicos**:
  1. `https://overpass.openstreetmap.fr/api/interpreter` (França - prioritário)
  2. `https://overpass.kumi.systems/api/interpreter`
  3. `https://overpass-api.de/api/interpreter` (Alemanha)
  4. `https://z.overpass-api.de/api/interpreter`
  5. `https://lz4.overpass-api.de/api/interpreter`
  Além disso, adicionou-se o cabeçalho oficial `User-Agent: ProtegEla-App/1.0`, exigido pelas diretrizes da comunidade OSM.
- **Resultado**: Alta disponibilidade e tolerância a falhas externas sem interrupção do serviço para o usuário final.

### ADR 03: Política de Cache no Dispositivo e Eliminação de Contingência Fictícia (RNF03, RNF10)
- **Problema**: O serviço do frontend continha uma lista estática mockada com delegacias fixas do centro de São Paulo como contingência para falhas de rede, o que exibia dados incorretos quando o app era utilizado em outras cidades ou bairros distantes.
- **Decisão**: A lista estática foi completamente removida de [supportLocations.ts](../apps/mobile/src/services/api/supportLocations.ts). O sistema opera exclusivamente com:
  1. Dados reais obtidos da API para a coordenada geográfica atual.
  2. Cache local persistido no aparelho via `AsyncStorage` (`@protegela:cached_support_locations`), preservando o histórico de locais reais visitados.
  3. Lista vazia controlada (`[]`) caso o aparelho esteja offline e ainda não possua cache daquela área.
- **Observação**: existe uma segunda chave de cache de locais de apoio em `storage/mapCache.ts` (`@protegela:cache:support_locations`); vale unificar.

### ADR 04: Busca Preditiva de Endereços com Resiliência no Cliente
- **Implementação**: Foi integrado o endpoint `GET /api/v1/addresses/suggestions?q=...` ao cabeçalho do mapa mobile.
- **Decisão de UX/Performance**:
  - Debounce de 300 ms nas digitações da usuária.
  - Cancelamento/descarte de respostas defasadas para evitar concorrência.
  - Fallback automático no cliente para o serviço público Nominatim (`nominatim.openstreetmap.org`) caso o backend ou a chave do ORS Pelias estejam indisponíveis.

### ADR 05: Flexibilização da Seleção de Localização no Registro de Incidentes (RF09)
- **Problema**: Vítimas de situações de perigo ou assédio costumam registrar o relato após saírem da cena e chegarem a um local seguro (residência, delegacia, transporte público). Se o aplicativo forçasse apenas o GPS em tempo real, os dados de manchas criminais seriam distorcidos.
- **Decisão**: A interface de [CreateReportBottomSheet.tsx](../apps/mobile/src/features/reports/components/CreateReportBottomSheet.tsx) agora permite à usuária:
  - Usar a localização GPS atual (padrão).
  - Buscar pelo nome da rua/bairro onde o incidente ocorreu.
  - Tocar diretamente no mapa para reposicionar o pino do relato com precisão.

### ADR 06: Refatoração Incremental do Backend com Métricas (PR #71)
- **Problema**: Funções longas e complexas, regras repetidas entre módulos e o tipo de paginação (`PageMeta`) definido dentro do módulo `comments`, mas usado por outros módulos.
- **Decisão**: Refatorar em nove lotes pequenos, sem alterar rotas, payloads, códigos de resposta, regras de negócio ou tabelas, medindo antes e depois. Principais mudanças:
  - `PageMeta` e a validação de paginação movidos para `core/pagination.py`.
  - Schemas de `auth` extraídos para `auth/schemas.py`.
  - Funções complexas de `reports`, `risk_zones`, `routes` e `support_locations` divididas.
  - Remoção de código sem uso.
- **Resultado**: nenhuma função com complexidade acima de 10, cobertura de linhas de 88,9% e 664 testes aprovados com PostgreSQL/PostGIS real. Detalhes em [qualidade_backend/relatorio_final.txt](qualidade_backend/relatorio_final.txt).

---

### ADR 07: Fronteiras entre Módulos e Contratos de Aplicação

- **Problema**: ciclo `auth ↔ users`, tipos de aplicação em `service.py`/schemas
  HTTP e manipulação direta de modelos de outros módulos dificultavam evolução
  independente e revisão das transações.
- **Decisão**: introduzir contratos de aplicação sem dependências HTTP/ORM e
  operações públicas nos módulos proprietários. Dependências HTTP de identidade
  passam à composição em `src/api`. Casos de uso de vários módulos ficam em
  `src/application`, que coordena os colaboradores usando a mesma sessão.
- **Transações**: exclusão de conta mantém a ordem de limpeza de comentários,
  interações, autoria e conta, seguida por um único commit. Helpers não fecham a
  transação. O chamador ou o ciclo de vida da sessão reverte falhas. Exclusão de
  relato mantém seu lock e o rollback já existentes; limpeza de comentários é
  fornecida por composição, evitando o ciclo `reports ↔ comments`.
- **Exceções de leitura**: `application/activity.py` pode acessar os modelos de
  relatos/comentários e `risk_zones/service.py` pode ler relatos/interações por SQL
  espacial. São read models explícitos para preservar joins e snapshots, sem
  permissão de escrita cruzada. A projeção pública de autores serve o join de
  comentários sem expor `User`.
- **Compatibilidade**: manter nomes e formatos dos schemas OpenAPI, rotas, erros,
  regras de negócio e tabelas. Pydantic pode representar contratos de aplicação;
  não é, por si só, uma dependência de HTTP.
- **Verificação**: testes estáticos de imports/ciclos e regressão com banco real,
  incluindo rollback da exclusão da conta. Não substituir esses testes apenas
  por métricas de complexidade ou cobertura.

---

## 4. Estado das Branches do Git

| Branch | Responsabilidade | Status Atual | Próxima Ação |
| :--- | :--- | :--- | :--- |
| **`develop`** | Linha principal de desenvolvimento integrado | Atualizada com as PRs #71 (refatoração do backend) e #72 (`v.0.1`) | Receber as branches de integração pendentes. |
| **`main`** | Versão estável | Atrás da `develop` (32 commits); tem 3 commits próprios (configuração do Supabase compartilhado, PRs #66 e #68) | Sincronizar com a `develop` quando houver uma versão estável. |
| **`feat/integration/telefones-orientacoes`** | Integração das telas de telefones e orientações com o backend (RF10, RF11) | Não mergeada | Abrir ou revisar a PR para a `develop`. |
| **`feat/integration/delegacias-emergency`** | Integração das telas de delegacias e emergência | Não mergeada | Verificar se ainda é necessária após a `v.0.1` e abrir a PR. |
| **`feat/integration/reports`** | Integração de relatos (inclui o commit de delegacias e emergência) | Não mergeada, com trabalho em andamento ("ainda faltam coisas") | Concluir e abrir a PR. |
| **`fix/bottom-navigation-on-all-screens-except-login`** | Barra inferior em todas as telas exceto login | Não mergeada (2 arquivos) | Verificar se ainda se aplica e abrir a PR. |
| **`feature/40-supabase-compartilhado`** | Documentação de ambiente Supabase compartilhado | Mergeada na `main`, não na `develop` | Decidir se entra na `develop`; o projeto usa PostgreSQL local. |

As demais branches remotas de funcionalidades (`front-end(Rotas)`, `refactor/backend`, `v.0.1`, `feat/recupera-senha`, etc.) já estão mergeadas na `develop` e podem ser arquivadas.

---

## 5. Pendências Técnicas Conhecidas

- **Endpoints declarados no app que não existem no backend**: `EMERGENCY.PANIC` (`/emergency/panic`) e `NOTIFICATIONS.PROXIMITY_ALERT` (`/notifications/proximity-alert`) em [endpoints.ts](../apps/mobile/src/services/api/endpoints.ts).
- **Hooks sem uso**: `features/shared/useScreenData.ts` e `useApiResource.ts` não são importados por nenhuma tela na `develop`.
- **Tela de demonstração**: `app/relatos-teste.tsx` / `ReportsMapDemoScreen.tsx` ainda fazem parte do app.
- **Tela principal grande**: `app/index.tsx` tem cerca de 2.100 linhas.
- **Backend**: `users` e `emergency` ainda têm schemas dentro de `router.py`; rate limit de rotas e endereços permanece em memória. O ciclo `auth ↔ users` e as fronteiras entre módulos foram tratados pelo ADR 07 (ver [architecture.md](architecture.md)).

---

## 6. Próximos Passos

1. **Mergear as branches de integração**: `feat/integration/telefones-orientacoes` (RF10, RF11) e, depois de revisadas, `delegacias-emergency` e `reports`.
2. **Completar os requisitos parciais**:
   - histórico de pesquisas e rotas na tela de histórico (RF04);
   - edição de comentários (RF08);
   - paradas nas rotas (RF15);
   - preferência de notificações (RF17).

### Pendências Futuras

- **RF13 — Alerta de zona de risco**: notificar a usuária (visual/sonoro) ao entrar ou se aproximar de uma zona de risco, inclusive durante a navegação. Exige implementar o módulo `notifications` no backend e o alerta no app, aproveitando a tarefa em segundo plano já existente em `features/routes/services/backgroundNavigation.ts`.
