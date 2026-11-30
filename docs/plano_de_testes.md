# Plano de Testes — ProtegEla

**Versão:** 1.0  
**Data:** Novembro/2026  
**Projeto:** ProtegEla — Aplicativo mobile de segurança feminina  
**Stack:** Expo/React Native (frontend) · FastAPI + PostgreSQL/Supabase (backend)

---

## 1. Escopo e Objetivos

Este documento descreve a estratégia de testes adotada no projeto ProtegEla, cobrindo:

- **Testes automatizados** implementados (backend unitário + validação estática TypeScript)
- **Testes manuais estruturados** (protocolo de execução por caso de uso)
- **Cobertura de requisitos não funcionais** (segurança, privacidade, LGPD)
- **Justificativa técnica** para as escolhas de estratégia

---

## 2. Estratégia de Testes

### 2.1 Por que testes automatizados de UI não foram implementados no mobile

React Native/Expo exige mocks pesados de módulos nativos para testes automatizados de interface:
- `expo-location` (GPS)
- `expo-secure-store` (armazenamento de tokens)
- `expo-camera`, `AsyncStorage`, `Linking`
- Mapas (`react-native-maps`)

A configuração do ambiente de testes (Jest + Detox para E2E nativo, ou RNTL para testes de componente) demanda um investimento de setup desproporcional para o MVP, sem garantia de estabilidade entre versões do SDK Expo.

**Decisão arquitetural:** concentrar testes automatizados na camada de lógica de negócio (backend Python), onde o risco de regressão silenciosa é maior (criptografia, permissões, integridade de dados), e complementar com protocolo de testes manuais estruturados para o frontend.

### 2.2 Camadas de verificação aplicadas

| Camada | Mecanismo | Cobertura |
|---|---|---|
| Lógica de negócio (backend) | pytest — testes unitários | Serviços críticos |
| Contratos de API (backend) | Pydantic + tipagem estrita | Todos os endpoints |
| Tipagem estática (frontend) | `npx tsc --noEmit` | Todos os arquivos `.tsx/.ts` |
| Lógica pura de rotas (frontend) | Jest — `navigationMath.test.ts` | Cálculo de navegação |
| Integração de API (frontend) | Jest — `addresses.test.ts`, `routes.test.ts` | Parsers de resposta |
| Funcionalidades completas | Protocolo manual (Seção 5) | Todos os RFs |

---

## 3. Testes Automatizados Implementados

### 3.1 Backend — `backend/tests/unit/test_user_service.py`

Executar com:
```bash
cd backend
pytest tests/unit/test_user_service.py -v
```

| ID | Teste | Cobertura |
|---|---|---|
| UT-01 | `test_register_user_success` | RF01 — cadastro válido cria conta |
| UT-02 | `test_register_duplicate_email` | RF01 — e-mail duplicado rejeitado |
| UT-03 | `test_login_success` | RF02 — login com credenciais corretas |
| UT-04 | `test_login_wrong_password` | RF02 — senha errada retorna 401 |
| UT-05 | `test_delete_account_correct_password` | RF17 — exclusão com senha correta |
| UT-06 | `test_delete_account_wrong_password` | RF17 — exclusão com senha errada bloqueada |
| UT-07 | `test_reports_anonymized_after_deletion` | LGPD — relatos anonimizados, não apagados |

**Resultado esperado:** 7/7 passando.

### 3.2 Frontend — Lógica de rotas e endereços

Executar com:
```bash
cd apps/mobile
npx jest
```

| Arquivo | O que testa |
|---|---|
| `navigationMath.test.ts` | Cálculo de bearing, distância entre coordenadas, detecção de desvio de rota |
| `addresses.test.ts` | Parser de resposta da API de endereços (Nominatim/OSM) |
| `routes.test.ts` | Parser de rotas do OpenRouteService, cálculo de tempo estimado |

### 3.3 Validação estática de tipos — TypeScript

```bash
cd apps/mobile
npx tsc --noEmit
# Resultado esperado: 0 erros
```

Garante ausência de erros de tipagem em todos os 40+ arquivos `.tsx/.ts` do projeto, incluindo contratos de API, hooks e componentes.

---

## 4. Cobertura de Requisitos Não Funcionais

### RNF01 — Desempenho / Tempo de Resposta

> **Requisito:** Respostas da API em menos de 2s em condições normais.

| Situação | Resultado observado | Status |
|---|---|---|
| API local (uvicorn + Supabase BR) | ~300ms | ✅ |
| API Render Free (EUA → Supabase BR) | 3–5s | ⚠️ Limitação de infraestrutura gratuita |
| Cache local (mapa, locais de apoio) | 0ms (AsyncStorage) | ✅ |

**Observação:** A latência do Render Free Tier é uma limitação de infraestrutura conhecida e documentada, não um defeito da aplicação. O cache local mitiga o impacto para dados já carregados.

**Teste não automatizado:** CT-RNF-01 (ver Seção 5).

---

### RNF02 — Disponibilidade

> **Requisito:** Sistema disponível para acesso.

| Mecanismo | Implementação |
|---|---|
| Backend hospedado | Render.com (auto-restart em crash) |
| Banco de dados | Supabase (SLA 99.9%) |
| Funcionalidades offline | Mapa carregado por tiles; cache de locais de apoio e relatos próximos em AsyncStorage |

---

### RNF03 — Usabilidade

> **Requisito:** Interface intuitiva; fluxo principal acessível sem manual.

Verificado via protocolo de testes de aceitação (Seção 5, grupo CT-RF03 a CT-RF09).

---

### RNF04 — Notificação persistente na navegação

> **Requisito:** App continua navegação mesmo com tela bloqueada (RF15).

Implementado via `expo-task-manager` + `expo-location` background task. Verificado em CT-RF15-02.

---

### RNF05 — Compatibilidade

> **Requisito:** Funcionar em Android (foco) e iOS.

| Plataforma | Verificação |
|---|---|
| Android (APK) | Build via EAS Build; testado em dispositivo físico |
| iOS | Código compartilhado; não testado em dispositivo físico (sem hardware Apple disponível) |
| Web (Expo Web) | Funcionalidades básicas acessíveis; mapa e GPS limitados por browser |

---

### RNF06 — Segurança / Criptografia de dados em repouso

> **Requisito:** E-mail e telefones de emergência cifrados no banco (AES-256/Fernet). Senhas com Argon2id.

| Verificação | Como foi testado |
|---|---|
| Senha nunca em texto plano | UT-03/UT-04: login via hash, sem acesso direto à senha |
| E-mail cifrado | UT-07: relatos anonimizados consultam usuário descriptografando e-mail |
| Telefone cifrado | Inspecionado no banco Supabase: coluna `phone_encrypted` ≠ valor original |
| Chaves fora do código-fonte | Variáveis de ambiente (`FIELD_ENCRYPTION_KEY`, não versionadas) |
| SQL Injection | SQLAlchemy com queries parametrizadas; Pydantic valida todos os inputs |

---

### RNF07 — Privacidade / LGPD / Minimização de geolocalização

> **Requisito:** Coordenadas GPS não armazenadas no servidor; processadas apenas em memória.

| Ponto | Status |
|---|---|
| Rota calculada em memória, não persistida | ✅ Confirmado no código (`routes.py`) |
| Relatos opcionalmente anônimos (RF09) | ✅ Campo `is_anonymous` |
| Conta excluída anonimiza relatos (não apaga) | ✅ UT-07 |
| `X-Device-Id` apenas para rate-limit, sem histórico | ✅ Sem tabela de rastreamento |

---

### RNF08 — Rate Limiting / Proteção contra abuso (RN06)

> **Requisito:** Máx. 5 tentativas de login por IP/10 min; rate limit em criação de relatos.

| Mecanismo | Implementação | Verificação |
|---|---|---|
| Login rate limit | `login_with_rate_limit()` no service | CT-RNF-08 (manual) |
| Relato rate limit | Middleware de device-id | CT-RNF-08b (manual) |

---

## 5. Protocolo de Testes Manuais

> **Como usar:** Execute cada caso de teste na ordem indicada. Marque o resultado como **✅ PASSOU**, **❌ FALHOU** ou **⚠️ PARCIAL**.

---

### Grupo 1 — Autenticação (RF01, RF02, RF16)

**Pré-condição:** App instalado, servidor backend acessível.

#### CT-RF01-01 — Cadastro com dados válidos
| Campo | Valor |
|---|---|
| **Pré-condição** | Usuária não possui conta com o e-mail testado |
| **Passos** | 1. Abrir app → tela de login → "Cadastrar" <br>2. Preencher: username, e-mail único, senha (≥8 chars, maiúscula, minúscula, número, símbolo), confirmar senha, contato de emergência <br>3. Clicar "Criar conta" |
| **Resultado esperado** | Conta criada; usuária redirecionada ao mapa logada |
| **Resultado obtido** | |
| **Status** | |

#### CT-RF01-02 — Cadastro com e-mail duplicado
| Campo | Valor |
|---|---|
| **Passos** | Repetir CT-RF01-01 com o mesmo e-mail já cadastrado |
| **Resultado esperado** | Mensagem de erro "e-mail já cadastrado"; conta não criada |
| **Status** | |

#### CT-RF01-03 — Cadastro com senha fraca
| Campo | Valor |
|---|---|
| **Passos** | Preencher cadastro com senha "12345678" (sem maiúscula/símbolo) |
| **Resultado esperado** | Campo de senha exibe erro de validação; submit bloqueado |
| **Status** | |

#### CT-RF01-04 — Campos obrigatórios vazios
| Campo | Valor |
|---|---|
| **Passos** | Submeter formulário de cadastro sem preencher e-mail |
| **Resultado esperado** | Erro de validação no campo vazio; submit bloqueado |
| **Status** | |

#### CT-RF02-01 — Login com credenciais corretas
| Campo | Valor |
|---|---|
| **Passos** | 1. Tela de login <br>2. Inserir e-mail e senha cadastrados <br>3. "Entrar" |
| **Resultado esperado** | Redirecionada ao mapa; nome/apelido exibido no drawer |
| **Status** | |

#### CT-RF02-02 — Login com senha errada
| Campo | Valor |
|---|---|
| **Passos** | Inserir e-mail correto e senha incorreta |
| **Resultado esperado** | Mensagem "credenciais inválidas"; sem acesso |
| **Status** | |

#### CT-RF02-03 — Persistência de sessão
| Campo | Valor |
|---|---|
| **Passos** | 1. Fazer login <br>2. Fechar completamente o app <br>3. Reabrir |
| **Resultado esperado** | Usuária permanece logada; nickname correto exibido |
| **Status** | |

#### CT-RF16-01 — Recuperação de senha
| Campo | Valor |
|---|---|
| **Passos** | 1. Tela de login → "Esqueci minha senha" <br>2. Inserir e-mail cadastrado <br>3. Verificar e-mail recebido <br>4. Copiar token do e-mail <br>5. Colar no campo "Token recebido por e-mail" <br>6. Inserir nova senha e confirmar |
| **Resultado esperado** | Senha alterada; login com nova senha funciona |
| **Status** | |

---

### Grupo 2 — Acesso sem login (RF03)

#### CT-RF03-01 — Acesso ao mapa sem autenticação
| Campo | Valor |
|---|---|
| **Passos** | Abrir app sem fazer login; não tocar em "Entrar" |
| **Resultado esperado** | Mapa carregado; marcadores de risco visíveis; botão SOS visível |
| **Status** | |

#### CT-RF03-02 — Restrição de funcionalidades sem login
| Campo | Valor |
|---|---|
| **Passos** | Sem login: tentar criar relato; tentar comentar |
| **Resultado esperado** | Modal de login exibida; funcionalidade bloqueada |
| **Status** | |

---

### Grupo 3 — Mapa e Pontos de Perigo (RF05, RF06, RF07)

#### CT-RF05-01 — Mapa interativo
| Campo | Valor |
|---|---|
| **Passos** | 1. Abrir app <br>2. Mover mapa (arrastar) <br>3. Dar zoom in/out (pinça) <br>4. Tocar no botão de localização |
| **Resultado esperado** | Mapa responde a gestos; mapa centraliza na localização atual |
| **Status** | |

#### CT-RF06-01 — Visualização de marcadores de risco
| Campo | Valor |
|---|---|
| **Passos** | Navegar no mapa pela região central de São Paulo |
| **Resultado esperado** | Marcadores coloridos visíveis; agrupamento em polígonos para relatos próximos |
| **Status** | |

#### CT-RF07-01 — Modal de ponto de perigo
| Campo | Valor |
|---|---|
| **Passos** | Tocar em um marcador de risco no mapa |
| **Resultado esperado** | Modal exibe: categoria, descrição, data/período, confirmações, seção de comentários |
| **Status** | |

---

### Grupo 4 — Comentários (RF08)

#### CT-RF08-01 — Leitura de comentários (sem login)
| Campo | Valor |
|---|---|
| **Passos** | Abrir modal de relato → seção Comentários |
| **Resultado esperado** | Comentários visíveis com autor e data |
| **Status** | |

#### CT-RF08-02 — Adicionar comentário (logado)
| Campo | Valor |
|---|---|
| **Pré-condição** | Usuária logada |
| **Passos** | 1. Abrir relato <br>2. Digitar comentário <br>3. Enviar |
| **Resultado esperado** | Comentário aparece na lista com nome da usuária e data atual |
| **Status** | |

#### CT-RF08-03 — Excluir comentário próprio
| Campo | Valor |
|---|---|
| **Passos** | Em comentário próprio → ícone de lixeira → confirmar |
| **Resultado esperado** | Comentário removido da lista |
| **Status** | |

#### CT-RF08-04 — Resposta a comentário
| Campo | Valor |
|---|---|
| **Passos** | Tocar "Responder" em um comentário → digitar resposta → enviar |
| **Resultado esperado** | Resposta aninhada exibida abaixo do comentário original |
| **Status** | |

---

### Grupo 5 — Registro de Relato (RF09)

#### CT-RF09-01 — Criar relato com dados completos
| Campo | Valor |
|---|---|
| **Pré-condição** | Usuária logada |
| **Passos** | 1. Mapa → botão "+" <br>2. Selecionar categoria (ex: Assédio) <br>3. Localização: usar atual <br>4. Descrição: "Teste de relato" <br>5. Data/período <br>6. Publicar |
| **Resultado esperado** | Relato aparece no mapa; marcador criado na posição correta |
| **Status** | |

#### CT-RF09-02 — Criar relato anônimo
| Campo | Valor |
|---|---|
| **Passos** | Repetir CT-RF09-01 ativando opção "Publicar anonimamente" |
| **Resultado esperado** | Relato publicado; autor exibido como "Anônima" |
| **Status** | |

---

### Grupo 6 — Histórico (RF04)

#### CT-RF04-01 — Visualizar histórico de atividade
| Campo | Valor |
|---|---|
| **Pré-condição** | Usuária logada com ao menos 1 relato ou comentário |
| **Passos** | Menu → "Meu histórico" |
| **Resultado esperado** | Lista de relatos e comentários próprios com data e tipo |
| **Status** | |

#### CT-RF04-02 — Filtrar por tipo
| Campo | Valor |
|---|---|
| **Passos** | No histórico → filtro "Apenas relatos" |
| **Resultado esperado** | Apenas relatos exibidos; comentários ocultados |
| **Status** | |

#### CT-RF04-03 — Filtrar por data
| Campo | Valor |
|---|---|
| **Passos** | No histórico → filtro "7 dias" |
| **Resultado esperado** | Apenas itens dos últimos 7 dias exibidos |
| **Status** | |

#### CT-RF04-04 — Excluir item do histórico
| Campo | Valor |
|---|---|
| **Passos** | No histórico → ícone excluir em um relato → confirmar |
| **Resultado esperado** | Item removido da lista; marcador removido do mapa |
| **Status** | |

---

### Grupo 7 — Botão de Pânico e Emergência (RF14)

#### CT-RF14-01 — Acionamento do SOS
| Campo | Valor |
|---|---|
| **Pré-condição** | Contato de emergência cadastrado |
| **Passos** | 1. Pressionar botão SOS (qualquer tela) <br>2. Confirmar na tela de emergência |
| **Resultado esperado** | Ligação iniciada para o contato principal cadastrado |
| **Status** | |

#### CT-RF14-02 — SOS sem contato cadastrado
| Campo | Valor |
|---|---|
| **Passos** | Acionar SOS com conta sem contato de emergência |
| **Resultado esperado** | Ligação iniciada para 190 |
| **Status** | |

---

### Grupo 8 — Rotas (RF15)

#### CT-RF15-01 — Calcular rota entre dois pontos
| Campo | Valor |
|---|---|
| **Passos** | 1. Buscar destino na barra de busca <br>2. Selecionar rota calculada |
| **Resultado esperado** | Rota traçada no mapa; tempo estimado exibido; zonas de risco evitadas |
| **Status** | |

#### CT-RF15-02 — Navegação com app minimizado
| Campo | Valor |
|---|---|
| **Passos** | 1. Iniciar rota <br>2. Pressionar Home no dispositivo (minimizar app) <br>3. Aguardar 1 minuto |
| **Resultado esperado** | Notificação persistente visível; app continua rastreando rota |
| **Status** | |

---

### Grupo 9 — Configurações e Conta (RF17)

#### CT-RF17-01 — Alterar username
| Campo | Valor |
|---|---|
| **Passos** | Configurações → Nome → editar → salvar |
| **Resultado esperado** | Novo nome exibido no drawer após salvar; persiste após logout/login |
| **Status** | |

#### CT-RF17-02 — Alterar contatos de emergência
| Campo | Valor |
|---|---|
| **Passos** | Configurações → Contatos de Emergência → editar → salvar |
| **Resultado esperado** | Novo contato salvo; usado no próximo acionamento do SOS |
| **Status** | |

#### CT-RF17-03 — Alterar senha (logado)
| Campo | Valor |
|---|---|
| **Passos** | Configurações → Segurança → senha atual + nova senha → confirmar |
| **Resultado esperado** | Senha alterada; login com nova senha funciona |
| **Status** | |

#### CT-RF17-04 — Excluir conta
| Campo | Valor |
|---|---|
| **Passos** | Configurações → Excluir conta → inserir senha atual → confirmar |
| **Resultado esperado** | Conta excluída; usuária deslogada; relatos permanecem anonimizados no mapa |
| **Status** | |

#### CT-RF17-05 — Alternar modo escuro/claro
| Campo | Valor |
|---|---|
| **Passos** | Configurações → ícone de lua/sol no drawer |
| **Resultado esperado** | Interface alterna entre modo escuro e claro |
| **Status** | |

---

### Grupo 10 — Locais de Apoio e Informações (RF10, RF11, RF12)

#### CT-RF10-01 — Números úteis
| Campo | Valor |
|---|---|
| **Passos** | Menu → "Telefones" |
| **Resultado esperado** | Lista com Disque 180, 190, 192 e contatos pessoais cadastrados |
| **Status** | |

#### CT-RF11-01 — Orientações de segurança
| Campo | Valor |
|---|---|
| **Passos** | Menu → "Orientações" |
| **Resultado esperado** | Tela com dicas sobre assédio, o que fazer em situações de risco, etc. |
| **Status** | |

#### CT-RF12-01 — Delegacias próximas
| Campo | Valor |
|---|---|
| **Passos** | Menu → "Delegacias" |
| **Resultado esperado** | Mapa com ícones de delegacias; lista das 5 mais próximas com distância |
| **Status** | |

---

### Grupo 11 — Requisitos Não Funcionais (manual)

#### CT-RNF-01 — Tempo de resposta (API Render)
| Campo | Valor |
|---|---|
| **Passos** | 1. Com o app apontando para `https://protegela.onrender.com` <br>2. Fazer login → carregar mapa → abrir relato |
| **Resultado esperado** | Carregamento em até 5s (primeira requisição após cold start pode ser maior) |
| **Status** | |

#### CT-RNF-06 — Proteção de campos sensíveis (injeção)
| Campo | Valor |
|---|---|
| **Passos** | 1. No campo de e-mail inserir: `test@test.com' OR '1'='1` <br>2. No campo de senha inserir: `' DROP TABLE users; --` <br>3. Submeter |
| **Resultado esperado** | Erro de validação de formato; nenhuma operação SQL executada |
| **Status** | |

#### CT-RNF-06b — Proteção XSS em comentários
| Campo | Valor |
|---|---|
| **Passos** | Publicar comentário com conteúdo: `<script>alert('xss')</script>` |
| **Resultado esperado** | Texto exibido como string literal; nenhum script executado |
| **Status** | |

#### CT-RNF-08 — Rate limit de login
| Campo | Valor |
|---|---|
| **Passos** | Tentar login com senha errada 6 vezes consecutivas |
| **Resultado esperado** | Na 6ª tentativa: erro de bloqueio temporário |
| **Status** | |

---

## 6. Resumo de Cobertura por Requisito

| Requisito | Tipo de teste | Casos |
|---|---|---|
| RF01 — Cadastro | Manual | CT-RF01-01 a 04 |
| RF02 — Login | Manual + Automatizado (UT-03/04) | CT-RF02-01 a 03 |
| RF03 — Acesso sem login | Manual | CT-RF03-01/02 |
| RF04 — Histórico | Manual | CT-RF04-01 a 04 |
| RF05 — Mapa interativo | Manual | CT-RF05-01 |
| RF06 — Pontos de perigo | Manual | CT-RF06-01 |
| RF07 — Modal de relato | Manual | CT-RF07-01 |
| RF08 — Comentários | Manual | CT-RF08-01 a 04 |
| RF09 — Registro de relato | Manual | CT-RF09-01/02 |
| RF10 — Telefones úteis | Manual | CT-RF10-01 |
| RF11 — Orientações | Manual | CT-RF11-01 |
| RF12 — Delegacias | Manual | CT-RF12-01 |
| RF14 — Botão SOS | Manual | CT-RF14-01/02 |
| RF15 — Rotas | Manual + Automatizado (`routes.test.ts`) | CT-RF15-01/02 |
| RF16 — Recuperação de senha | Manual | CT-RF16-01 |
| RF17 — Configurações/Conta | Manual + Automatizado (UT-05/06/07) | CT-RF17-01 a 05 |
| RNF — Segurança/Privacidade | Manual + Automatizado (UT-07) | CT-RNF-01, 06, 06b, 08 |

---

## 7. Ferramentas Utilizadas

| Ferramenta | Finalidade |
|---|---|
| **pytest** | Testes unitários do backend Python |
| **Jest** | Testes unitários de lógica pura no frontend |
| **TypeScript Compiler (`tsc`)** | Validação estática de tipos em tempo de build |
| **Pydantic** | Validação de schema em todos os endpoints da API |
| **SQLAlchemy (ORM)** | Queries parametrizadas — proteção contra SQL Injection |
| **Protocolo manual (este doc)** | Verificação de fluxos de UI e requisitos não funcionais |

---

## 8. Critérios de Aceite Geral

O sistema é considerado **aprovado para release** quando:

- [ ] Todos os 7 testes unitários do backend passam (`pytest`)
- [ ] TypeScript compila sem erros (`tsc --noEmit`)
- [ ] Todos os casos de teste manuais dos Grupos 1–10 marcados como ✅
- [ ] Nenhum caso dos Grupos de Segurança (CT-RNF-06, 06b, 08) marcado como ❌
