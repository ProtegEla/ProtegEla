# ProtegEla

Este projeto é produto das disciplinas MAC0332 - Engenharia de Software e MAC0413 - Tópicos Avançados em Programação Orientada a Objetos.

## Descrição do Problema

O problema escolhido é a insegurança vivida pelas mulheres em espaços públicos, devido a crimes de assédio, abuso sexual, assaltos, furtos e violência contra a mulher. Essa insegurança restringe a sua autonomia, pois muitas vezes é difícil saber que ruas devem ser evitadas, que ruas têm maior histórico de furtos, etc. Assim, o ProtegEla propõe a visualização fácil de áreas perigosas na cidade de São Paulo, principalmente pensando nas mulheres, e também possibilita o compartilhamento de relatos e avisos sobre certos pontos.

## API de Dados Abertos

A solução tecnológica proposta integrará de forma efetiva os dados abertos do ecossistema global do OpenStreetMap (OSM) por meio de sua interface de dados brutos, a Overpass API, de forma combinada à API de mobilidade do OpenRouteService.

Para que a API não seja apenas visual na geração do mapa, também usaremos a Overpass API para que, a partir da informação da localização da usuária, o aplicativo consiga consultar as delegacias e estruturas estratégicas de segurança para a usuária, caso ela precise de ajuda ou tenha o conhecimento de destaque sobre esses locais sem precisar de uma busca específica por esses estabelecimentos.

Como a proposta deve oferecer rotas de navegação inteligentes que priorizem o bem-estar do usuário, o sistema integrará esses dados de localização com o motor do OpenRouteService, utilizando o recurso nativo de restrição geométrica da API. O aplicativo vai enviar as coordenadas das zonas de risco, mapeadas de forma colaborativa pelas próprias usuárias em um fórum, para que o algoritmo calcule caminhos alternativos. Essa abordagem permite criar níveis configuráveis de desvio, evitando que a usuária passe por ruas desertas ou com alto índice de incidentes, sem gerar voltas desnecessárias quando o nível de alerta do local for moderado.

---

## Como Executar Localmente

O projeto é um monorepo com **Backend** (`backend/`, FastAPI + PostgreSQL/PostGIS) e **Frontend Mobile/Web** (`apps/mobile/`, React Native + Expo).

> **Observação sobre os arquivos `.env`:** o `.env.example` na raiz é apenas uma referência global simplificada. Para executar o projeto, configure os arquivos individuais em `backend/.env` e `apps/mobile/.env`.

### 1. Backend (`backend/`)
1. Copie `backend/.env.example` para `backend/.env` e preencha:
   - Banco PostgreSQL + PostGIS local (`DATABASE_URL`, `DATABASE_SYNC_URL`).
   - Chaves obrigatórias de segurança: `APP_SECRET_KEY`, `FIELD_ENCRYPTION_KEY` (Fernet) e `FIELD_LOOKUP_KEY`.
   - `OPENROUTESERVICE_API_KEY`: chave gratuita do OpenRouteService para cálculo de rotas e autocomplete de endereços (a Overpass API é pública e não exige chave; caso queira usar outro provedor de rotas compatível, basta ajustar as URLs no `.env`).
   - `SMTP_*`: opcional para subir a API; necessário apenas para testar o envio real de e-mail na recuperação de senha.
2. Instale as dependências e aplique as migrações:
   ```bash
   cd backend
   pip install -r requirements.txt
   alembic upgrade head
   ```
3. Inicie o servidor na porta padrão `8000` (recomendada pelo `.env.example`; se mudar a porta, atualize também `EXPO_PUBLIC_API_BASE_URL` no mobile):
   ```bash
   uvicorn src.main:app --reload --port 8000
   ```

### 2. Frontend Mobile / Web (`apps/mobile/`)
1. Copie `apps/mobile/.env.example` para `apps/mobile/.env`.
   - `EXPO_PUBLIC_API_BASE_URL`: por padrão aponta para `http://localhost:8000/api/v1` (use `http://10.0.2.2:8000/api/v1` no emulador Android ou `http://<SEU_IP_LOCAL>:8000/api/v1` em dispositivo físico).
   - `EXPO_PUBLIC_ENVIRONMENT`: opcional (padrão `development`).
2. Instale as dependências e inicie o Expo:
   ```bash
   cd apps/mobile
   npm install
   npx expo start
   ```

---

## Documentação

- [Arquitetura](docs/architecture.md)
- [Contratos da API](docs/api_contracts.md)
- [Estado Atual e Decisões Técnicas](docs/estado_atual.md)
- [Relatório de Implementação e Testes](docs/relatorio_implementacao_e_testes.md)
