# Relatório de Implementação e Testes — ProtegEla

**Entrega 3 — Implementação e Testes**  
**Data:** Novembro/2026  
**Branch de referência:** `v.0.1`  
**Versão do aplicativo:** 1.0.0  
**API em produção:** `https://protegela.onrender.com/api/v1`

---

## 1. Arquitetura da Solução Implementada

O ProtegEla adota o padrão **Cliente-Servidor** em um **monorepo**, com o mesmo código-fonte servindo Android, iOS e Web.

| Camada | Tecnologia | Observação |
|---|---|---|
| Frontend mobile/web | React Native + Expo SDK 54, Expo Router | Mapa via Leaflet em WebView |
| Backend | Python 3.12 + FastAPI (Monólito Modular) | Deploy no Render (plano gratuito) |
| Banco de dados | PostgreSQL + PostGIS | Supabase (produção) / local (desenvolvimento) |
| Autenticação | JWT (access 60 min + refresh 7 dias) | Tokens no SecureStore (mobile) |
| Criptografia | Fernet (campos sensíveis) + Argon2id (senhas) | E-mail, telefones cifrados no banco |
| APIs externas | OpenRouteService, Overpass (OSM), Nominatim | Resiliência com fallback entre espelhos |

A documentação completa da arquitetura está em [`docs/architecture.md`](architecture.md) e as decisões técnicas (ADRs) em [`docs/estado_atual.md`](estado_atual.md).

---

## 2. Funcionalidades Implementadas

### 2.1 Concluídas

| Requisito | Descrição | Status |
|---|---|---|
| RF01 | Cadastro com contatos de emergência | ✅ Concluído |
| RF02 | Login com e-mail e senha (JWT) | ✅ Concluído |
| RF03 | Acesso sem login via device_id | ✅ Concluído |
| RF05 | Mapa interativo com localização | ✅ Concluído |
| RF06 | Marcadores de perigo (relatos + SSP-SP) | ✅ Concluído |
| RF07 | Modal com detalhes, confirmação e denúncia | ✅ Concluído |
| RF09 | Registro de incidente (GPS, busca ou mapa) | ✅ Concluído |
| RF10 | Telefones úteis (180, 181, 190, 192, 188) com discador direto | ✅ Concluído |
| RF11 | Orientações de segurança e card de emergência (190) | ✅ Concluído |
| RF12 | Delegacias próximas no mapa e lista | ✅ Concluído |
| RF14 | Botão de pânico com ligação ao contato principal | ✅ Concluído |
| RF15 | Rota segura com avaliação de risco, navegação e alerta de desvio (>30%) | ✅ Concluído |
| RF16 | Recuperação de senha por e-mail (funcional em local/VPS; SMTP bloqueado no Render gratuito) | ✅ Concluído |
| RF17 | Configurações (apelido, contatos cifrados, senha, exclusão de conta e tema claro/escuro) | ✅ Concluído |

### 2.2 Parcialmente Implementadas

| Requisito | Concluído | Pendente |
|---|---|---|
| RF04 — Histórico | Backend com endpoints de atividade. Tela lista relatos e comentários | Histórico de pesquisas e rotas não exibido; edição de itens não implementada |
| RF08 — Comentários | Listar, criar e excluir | Edição de comentário não implementada no app |

### 2.3 Pendências Futuras (fora do escopo desta versão)

| Requisito | Situação |
|---|---|
| RF13 — Alerta de zona de risco | O módulo `notifications` no backend é apenas um placeholder. A tarefa em segundo plano da navegação pode servir de base para implementação futura |

---

## 3. Integração com API de Dados Abertos

O sistema integra dados do OpenStreetMap via **Overpass API** e da **Secretaria de Segurança Pública de São Paulo (SSP-SP)**:

**OpenStreetMap / Overpass:**
- Delegacias próximas (`/support-locations/nearby`) com fallback automático entre 5 espelhos públicos
- Vias na área da rota para avaliação de risco durante o cálculo de rotas seguras
- A integração implementou resiliência em cascata (ADR 02 em [`estado_atual.md`](estado_atual.md)) por conta da instabilidade frequente do servidor principal da Overpass

**Dados SSP-SP:**
- Registros de ocorrências criminais importados via script `import_ssp.py` para a tabela `ssp_safety_records`
- Combinados com relatos dos usuários para compor a pontuação de risco geoespacial das zonas de perigo
- Metodologia documentada em [`ssp_data_methodology.md`](ssp_data_methodology.md)

**OpenRouteService:**
- Cálculo de rotas alternativas a pé com avaliação de risco comparativo entre candidatas
- Autocomplete de endereços via ORS Pelias, com fallback para Nominatim

---

## 4. Plano e Resultados de Testes

### 4.1 Estratégia adotada

A estratégia de testes combinou três camadas complementares, respeitando as restrições técnicas do ecossistema React Native/Expo:

**Por que testes de UI automatizados não foram implementados no mobile:**  
Expo exige mocks pesados de módulos nativos (`expo-location`, `expo-secure-store`, `AsyncStorage`, módulos de mapa) para qualquer teste de componente ou E2E. O setup de ferramentas como Detox ou RNTL tem custo de configuração desproporcional para o MVP e instabilidade conhecida entre versões do SDK. A decisão foi concentrar automação onde o risco de regressão é maior (lógica de negócio do backend) e complementar com protocolo manual estruturado para o frontend.

| Camada | Mecanismo | Cobertura |
|---|---|---|
| Lógica de negócio (backend) | pytest — unitários e integração com PostgreSQL/PostGIS real | Serviços, contratos, migrações |
| Verificação de arquitetura | pytest — testes estáticos de imports e ciclos (ADR 07) | Fronteiras entre módulos |
| Tipagem estática (frontend) | `tsc --noEmit` | Todos os arquivos `.tsx/.ts` |
| Lógica pura (frontend) | Jest | Cálculos de navegação, parsers de API, storage |
| Funcionalidades completas | Protocolo manual documentado | Todos os RFs listados |

### 4.2 Resultados dos testes automatizados

**Executados em:** 30/11/2026 — Branch `refactor/backend-architecture` / commit `aa156307`  
**Evidências:** `docs/evidencias_testes/2026-11-30/`

| Suite | Resultado | Detalhes |
|---|---|---|
| Backend — pytest (unitários + integração) | ✅ **690/690 aprovados** | 419 unitários + 271 integração; 77,66 s |
| Frontend — Jest (7 suítes) | ✅ **43/43 aprovados** | 0,812 s |
| TypeScript — `tsc --noEmit` | ✅ **Sem erros** | — |

**Cobertura do backend** (sobre `src/`, com ramificações):
- Linhas: 91,93% (2.471 de 2.688)
- Ramificações: 80,50% (351 de 436)

**Cobertura do frontend** (somente os 8 arquivos carregados pelas suítes Jest — não representa o app inteiro):
- Linhas: 83,77% (191 de 228)
- Ramificações: 77,70% (122 de 157)

### 4.3 O que os testes cobrem

**Backend:**
- Cadastro, validação, e-mail duplicado, criptografia, senha forte, login, tokens JWT, limite de tentativas
- Recuperação de senha: token, expiração, uso único, troca de senha, resposta genérica para falhas de entrega
- Relatos: criação, edição, exclusão, categorias, coordenadas, confirmações, denúncias, anonimato, paginação, concorrência
- Comentários: encadeamento, permissões, ocultação de relatos, rollback
- Privacidade/LGPD: separação de dados entre contas, anonimização de relatos após exclusão de conta, retenção do histórico (30 dias)
- Zonas de risco: agrupamento espacial PostGIS, pesos temporais, importação SSP-SP, composição de trechos, avaliação de rotas, desvio acima de 30%
- Migrações: upgrade/downgrade Alembic, integridade de chaves estrangeiras, compatibilidade entre modelos e schema
- Arquitetura (ADR 07): ausência de ciclos entre módulos, contratos de aplicação, fronteiras de escrita, helpers transacionais

**Frontend (Jest):**
- Busca de endereços para relatos
- Validação de coordenadas e representação de relatos
- Cálculos auxiliares de navegação (bearing, distância, detecção de desvio de rota)
- Serviços de endereços, rotas e locais de apoio (parsers de resposta)
- Armazenamento e cache local

### 4.4 Lacunas conhecidas e o que ficou fora do escopo

Os itens abaixo não foram cobertos pelos testes automatizados e representam **pendências de validação**, não cenários aprovados:

- Testes de aceitação manual completos pelas telas do app em dispositivo físico
- Chamadas nativas reais (GPS, permissões Android/iOS, notificação com app minimizado)
- Entrega SMTP real em produção via Render (funciona normalmente em desenvolvimento local e VPS; bloqueada exclusivamente pelo plano gratuito do Render na porta 587, detalhada na seção 6)
- Medições de desempenho em rede real (4G/5G, Wi-Fi)
- Validação em iOS físico
- Auditoria de segurança completa e teste de carga
- RF13 (alerta de zona de risco) ainda não implementado

**Lacunas nos próprios testes automatizados:**
- `users/service.py` tem 29,73% de cobertura de linhas
- `auth/email.py` tem 33,33% de cobertura — a simulação de envio não valida conexão SMTP nem entrega
- Scripts `history/cleanup.py` e `risk_zones/import_ssp.py` têm cobertura zero nesta medição

---

## 5. Refatorações Realizadas

### 5.1 Refatoração do backend (PR #71)

Executada em 9 lotes independentes, sem alteração de rotas, payloads, códigos de resposta, regras de negócio ou schema do banco:

| O que foi feito | Resultado |
|---|---|
| `PageMeta` e validação de paginação movidos para `core/pagination.py` | Reaproveitado por 4 módulos sem duplicação |
| Schemas de `auth` extraídos para `auth/schemas.py` | Alinhado com o padrão dos outros módulos |
| Funções longas divididas em `reports`, `risk_zones`, `routes` e `support_locations` | Nenhuma função com complexidade acima de 10 |
| Remoção do cliente ORS legado sem uso em `support_locations` | Redução de código morto |
| Introdução de contratos de aplicação (`contracts.py`, `public.py`) | Eliminou ciclo `auth ↔ users`; fronteiras documentadas em ADR 07 |

**Métricas antes e depois da refatoração** (relatório completo em [`qualidade_backend/relatorio_final.txt`](qualidade_backend/relatorio_final.txt)):
- Cobertura de linhas: passou de 88,9% para 91,93%
- Testes aprovados: de 664 para 690
- Complexidade ciclomática: nenhuma função acima de 10

### 5.2 Correções incrementais no frontend (branch `v.0.1`)

| Problema corrigido | Solução |
|---|---|
| Apelido sempre voltava ao trecho do e-mail após logout/login | Adicionado `GET /users/me` no login para buscar username real do banco; `PATCH /users/me` chamado ao salvar configurações |
| Campo e-mail editável nas configurações (risco de inconsistência) | Campo tornado `editable={false}` — e-mail é chave de identidade e não deve ser alterado pelo app |
| Notificação persistente não aparecia na primeira navegação | `app.json` recebeu permissões `FOREGROUND_SERVICE_LOCATION` e `isAndroidForegroundServiceEnabled: true`; segundo build funcionou corretamente |
| `GET /users/me` retornava 405 | Deploy desatualizado no Render; resolvido com aguardo do redeploy automático |
| Tokens 401 não acionavam logout automático | `AuthContext` registra callback no interceptor Axios via `setOnUnauthorized()` |

### 5.3 Como funciona o cálculo de risco das rotas (RF15)

O cálculo de risco compara as rotas candidatas a pé retornadas pelo OpenRouteService usando dados históricos da SSP-SP e relatos comunitários confirmados:

1. **Ponderação de ocorrências (`routing_weights()` em `risk_zones/service.py`):**

| Fonte | Critério temporal / validação | Peso aplicado |
|---|---|---|
| SSP-SP (`ssp_safety_records`) | Últimos 12 meses | `2.0` |
| SSP-SP (`ssp_safety_records`) | Mais de 12 meses | `0.5` |
| Relatos de usuárias | ≥ 3 confirmações nos últimos 6 meses | `(1 + confirmações) × 1.0` |
| Relatos de usuárias | ≥ 3 confirmações com mais de 6 meses | `(1 + confirmações) × 0.5` |
| Relatos de usuárias | Menos de 3 confirmações | Descartado do cálculo |

2. **Projeção espacial e atribuição às vias (PostGIS):**
   - As geometrias são projetadas para `EPSG:31983` (sistema métrico SIRGAS 2000 / UTM 23S).
   - Cada ocorrência ponderada é associada à via mais próxima do OpenStreetMap dentro de uma tolerância de **20 metros**.

3. **Cálculo de exposição da rota:**
   - Para cada trecho da rota candidata, calcula-se:  
     $$\text{exposure\_score} = \sum (\text{comprimento do trecho em metros} \times \text{peso da via})$$
   - As rotas candidatas são ordenadas do menor para o maior `exposure_score`, permitindo ao app destacar a opção mais segura.

**Limitações atuais do algoritmo:**
- **Cobertura geográfica:** restrito à Região Metropolitana de São Paulo (longitude `-47.5` a `-45.5`, latitude `-24.5` a `-22.5`).
- **Área máxima e tempo limite:** consultas limitadas a `100 km²` e timeout de `12 segundos` para evitar sobrecarga no banco/Overpass.
- **Ausência de dados:** quando não há ocorrências mapeadas na região da rota, o backend retorna o status `no_mapped_data` e o app exibe a rota normalmente sem penalidade.

---

## 6. Pendências, Limitações e Dívidas Técnicas

### 6.1 Pendências funcionais

**RF13 — Alerta de proximidade de zona de risco:**  
O módulo `notifications` no backend contém apenas um endpoint de status placeholder. A funcionalidade requer implementar a lógica de verificação de proximidade no serviço em segundo plano (`backgroundNavigation.ts`), que já rastreia a localização durante a navegação, e o envio de notificação local ao entrar em raio de zona de risco. O alerta visual/sonoro foi deliberadamente deixado fora do escopo desta versão por envolver ajustes em múltiplas camadas.

**RF16 — Recuperação de senha em produção:**  
O fluxo de recuperação de senha está implementado e **funciona completamente em desenvolvimento local e em qualquer VPS**, com geração, armazenamento, validação de token e envio via SMTP. A limitação está exclusivamente na infraestrutura escolhida para produção: o **Render no plano gratuito bloqueia conexões SMTP de saída na porta 587**, impedindo o envio de e-mails via Gmail/SMTP convencional. A solução para produção no Render seria substituir `smtplib` por uma API HTTP de e-mail transacional (SendGrid, Resend ou similar), que utiliza porta 443 — sem restrição na plataforma. Essa troca não foi realizada por envolver um novo serviço externo com chave de API adicional.

**RF17 — Preferências de notificação:**  
O app utiliza o diálogo nativo de permissão de notificações do sistema operacional Android, exibido ao iniciar a primeira navegação. Esse comportamento é o padrão esperado em aplicativos móveis e permite à usuária gerenciar a permissão diretamente pelas configurações do sistema, não sendo necessária uma tela interna dedicada a preferências de notificação.

### 6.2 Limitações de ambiente e infraestrutura

**Latência do backend em produção:**  
O backend está hospedado no Render (plano gratuito, região US-East), enquanto o banco de dados Supabase está em `aws-1-sa-east-1` (São Paulo). A distância geográfica entre os servidores e a natureza do plano gratuito resultam em latências médias de 3–5 segundos por requisição. Essa latência é uma característica da infraestrutura escolhida, não um bug ou falha de código. Em uma implantação em VPS própria com banco local (como no desenvolvimento), as respostas são significativamente mais rápidas.

**Validação em iOS:**  
A compatibilidade com iOS não foi validada em dispositivo físico. O ambiente de build iOS exige conta Apple Developer (\$99/ano) e, idealmente, um Mac para o ambiente completo. Pelo Expo EAS Build, o IPA pode ser gerado na nuvem sem Mac, mas o teste em dispositivo depende do TestFlight — fluxo que envolve aprovação da Apple e custos adicionais. A validação funcional foi feita exclusivamente em Android físico e emulador.

**Rate limit em memória:**  
O controle de limite de requisições para rotas e endereços (`ROUTE_REQUESTS_PER_MINUTE`, `ADDRESS_SEARCH_REQUESTS_PER_MINUTE`) utiliza uma janela deslizante em memória por processo. Com múltiplos workers do uvicorn, o limite não é global — cada worker tem sua própria janela. Em produção no Render (plano gratuito, 1 worker), o comportamento é correto.

### 6.3 Dívidas técnicas

**Frontend:**
- `app/index.tsx` concentra aproximadamente 2.100 linhas — tela do mapa deve ser decomposta em componentes e hooks menores
- Várias telas importam `src/services/api/` diretamente, sem passar pela camada de features; o padrão ideal seria hooks intermediários
- **Dois caches paralelos para locais de apoio:**
  - `localStorage.ts` (`@protegela:cached_support_locations`): armazena uma lista simples em JSON sem TTL e sem consciência de localização, usada pela tela de lista de delegacias via `supportLocations.ts` como fallback offline.
  - `mapCache.ts` (`@protegela:cache:support_locations`): implementa cache em memória + `AsyncStorage` com TTL de 10 minutos, raio geográfico de 500 m e retorno `{items, fresh}`, usado pelo mapa para exibir marcadores de delegacias.
  - **Motivo:** foram desenvolvidos em paralelo para necessidades distintas (lista estática vs. marcadores georreferenciados no mapa). Há razão lógica para a separação inicial, mas unificá-los em uma única camada eliminaria duplicação e facilitaria a manutenção.
- Hooks `useScreenData.ts` e `useApiResource.ts` em `features/shared/` não são usados por nenhuma tela
- A tela de demonstração `app/relatos-teste.tsx` ainda faz parte do bundle de produção

**Backend:**
- `users` e `emergency` ainda declaram schemas Pydantic dentro do `router.py`; os demais módulos já usam `schemas.py`
- Os `models.py` de `emergency`, `notifications`, `routes` e `support_locations` não declaram tabelas — contêm apenas comentários de responsabilidades futuras
- Rate limit de rotas e endereços em memória (limitação descrita na seção 6.2)

**Processo:**
- Ampliar automação no frontend priorizando fluxos críticos (autenticação, envio de relato, SOS) antes de investir em E2E amplo com Detox
- Consolidar integração contínua: executar `pytest`, `jest` e `tsc --noEmit` automaticamente a cada Pull Request
- Formalizar evidências de teste: logs, capturas de tela, versão do aplicativo e resultado por cenário para cada ciclo de validação manual
- Manter a matriz de requisitos sincronizada com o backlog e as branches ativas
- Documentar os endpoints `GET /users/me` e `PATCH /users/me` em [`api_contracts.md`](api_contracts.md)

---

## 7. Conclusão e Resultados

O desenvolvimento do ProtegEla resultou em uma aplicação funcional com arquitetura cliente-servidor, frontend mobile e web baseado em React Native/Expo, backend em FastAPI e persistência geoespacial em PostgreSQL/PostGIS. A integração com APIs externas de dados abertos (OpenStreetMap/Overpass e dados SSP-SP) é operacional e documentada com decisões técnicas de resiliência.

**O que foi efetivamente demonstrado na versão atual:**
- Cadastro, login, logout e recuperação de senha (fluxo completo em ambiente local/VPS; envio de e-mail em produção dependente de substituição do SMTP por API HTTP no Render)
- Mapa interativo com marcadores de zonas de risco combinando dados SSP-SP e relatos de usuárias
- Criação, visualização e exclusão de relatos e comentários com suporte a anonimato
- Busca de delegacias próximas com resiliência e fallback
- Cálculo de rota segura com avaliação de risco e navegação ativa com notificação persistente
- Botão de pânico com ligação direta ao contato principal ou 190
- Telefones úteis e orientações de segurança funcionais no app
- Configurações de perfil (apelido, contatos de emergência) com persistência no banco

**O que a suíte de testes valida:**
- 690 testes automatizados passando no backend com banco real (PostgreSQL/PostGIS)
- 43 testes passando no frontend para lógica pura e parsers
- Verificação estática de tipos sem erros em todo o código TypeScript
- Cobertura de 91,93% das linhas do backend com 80,50% das ramificações

A implementação foi incremental e a matriz de requisitos registra explicitamente o que foi concluído, o que ficou parcial e o que é pendência futura. O projeto apresenta base técnica sólida para continuidade, com as limitações documentadas neste relatório e no [`estado_atual.md`](estado_atual.md).

**Próximas prioridades:**
1. Substituir SMTP por API HTTP de e-mail transacional para habilitar recuperação de senha em produção no Render
2. Implementar RF13 (alerta de proximidade) aproveitando a tarefa de background existente
3. Reduzir o tamanho de `app/index.tsx` decompondo em componentes menores e unificar os caches de locais de apoio
4. Consolidar pipeline de CI com execução automática dos testes a cada PR
5. Integrar opcionalmente telefones úteis e orientações ao backend caso seja necessário atualizar o conteúdo sem novo build
