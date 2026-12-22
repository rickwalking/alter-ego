# Alter-Ego — Generalização da plataforma editorial
## Epic T3 | Plano de Spec-driven Development (SDD)

**Status:** proposta para Shaping / validação arquitetural, não Ready  
**Data:** 15/12/2026  
**Baseline:** `rickwalking/alter-ego`, `main`, commit `c5e42c2721bd85a06b2be97908a5dee81f7b8a1a`  
**Destino sugerido:** `docs/plans/business-profile-generalization.md`  
**Escopo inicial:** criação editorial, pesquisa, imagens, aprovação, calendário editorial e publicação social; piloto em corretora de seguros.  
**Identificadores:** GEN-01 a GEN-12 são rótulos de planejamento, não IDs AE alocados no repositório.

> **Recorte para a beta de apresentação (22/12/2026).** Epic AE-0645, ADR-0032. Como no plano, cada empresa
> tem a própria instância, já na beta (AE-0664). A beta diverge em três pontos: (1) perfis são arquivos YAML
> versionados com snapshot no projeto, e a edição pelo dashboard fica para depois (AE-0662); (2) o piloto é seguro de
> vida, no lugar da Corretora Horizonte; (3) entram um template visual próprio e um gate contra conteúdo genérico
> (AE-0653, AE-0654). A empresa de seguros aprova a redação antes de qualquer apresentação ou publicação (AE-0656).
>
> GEN-01: AE-0646 · GEN-02: AE-0647, AE-0648 · GEN-03: AE-0650 · GEN-04: AE-0651, AE-0652, AE-0656 ·
> GEN-05: AE-0649, AE-0653 · GEN-06: AE-0660 · GEN-07: AE-0654, AE-0655 · GEN-08: AE-0658, AE-0661 ·
> GEN-09: AE-0657, AE-0662 · GEN-10: AE-0663 · GEN-11: AE-0664 · GEN-12: AE-0659, AE-0665

## 1. Resumo executivo

Transformar o Alter-Ego de uma plataforma editorial configurada para uma marca pessoal de tecnologia em um produto configurável para diferentes empresas, sem forks por segmento e sem regressões na operação atual. A meta é que uma nova empresa possa ser configurada por dados versionados (perfil empresarial, persona, política editorial, identidade visual, fontes, canais e credenciais), sem editar código de produção ou copiar o workflow LangGraph.

**Decisão proposta:** começar com uma implantação isolada por empresa, sobre o mesmo código-base e imagem de release. O deployment atual preserva sua configuração e passa por uma migração compatível. O núcleo será independente de segmento; os perfis e políticas serão explicitamente selecionados. Multi-tenancy compartilhado, autosserviço comercial e Gmail/Google Calendar ficam fora do piloto; são epics posteriores, não dependências da generalização editorial. O calendário editorial existente continua no escopo.

**Resultado de negócio:** um operador de corretora inicia ou recebe uma proposta de carrossel, revisa o conteúdo pelo Telegram ou dashboard, aprova ou rejeita, agenda ou publica na conta correta. A plataforma preserva a marca, o conteúdo factual, a voz e as regras de conformidade em todas as etapas. Não se exige que o cliente conheça IA, prompts ou serviços de infraestrutura.

## 2. Evidências e limites da análise

### 2.1 Baseline confirmado

| Evidência no código | Problema ou oportunidade | Ação proposta |
|---|---|---|
| `agents/prompts/alter_ego/v4/system.md:6`, `agents/alter_ego_agent.py:73` | Identidade pessoal literal no chat e no fallback Python | Selecionar identidade por perfil; não simular ser uma pessoa real no perfil empresarial |
| `agents/prompts/carousel/v7/hook.yaml:7–8`, `outline.yaml:7–9`, `content.yaml`, `caption_prompt.yaml` | Série Radar IA, exemplos de programação, perspectiva de quem constrói IA e hashtags fixas | Novas versões e routing por política editorial; preservar v7 |
| `agents/prompts/carousel_pov/v2/outline.yaml:61`, `v5/content.yaml:77`; `carousel_pov_news/v2/outline.yaml`, `v5/content.yaml:70–94` | Exemplos obrigatórios de software | Parametrizar evidências e exemplos do domínio; manter tese confirmada |
| `agents/prompts/persona/v1/enforce.yaml:26` | Incentiva relatos pessoais; entra em tensão com a proibição de inventar experiências | Nova versão com experiências verificadas e voz institucional ou pessoal explícita |
| `agents/prompts/persona_pov/v1/context.yaml`, `carousel_rubric/v1/content_criteria.yaml` | Já recebem dados estruturados | Reutilizar com política de voz e conformidade |
| `agents/prompts/registry.py` | YAML/Jinja2 versionado; Undefined padrão pode silenciar dados obrigatórios | Validação de schema e StrictUndefined para novas versões, sem alterar globalmente as antigas |
| `ops/grokbot/grok-bot/v3/routine.md:22–30` | Pesquisas de IA e audiência de desenvolvedores fixas; agendamento e mix editorial específicos | Separar rotina operacional da política do perfil; manter credencial do Scout sem permissão de publicação |
| `agents/skills/carousel-pipeline/phases/research/SKILL.md:26–28` | Fontes preferenciais de tecnologia | Selecionar fontes/estratégia por perfil e verificar evidências |
| `agents/skills/carousel-pipeline/_shared/design-system.md`, `_shared/image-generation.md` | Paletas, fallback e imagens vinculados a tecnologia | Brand kit e estilo por perfil, auditoria do renderer efetivamente utilizado |
| `agents/prompts/blog/v2/system.md:1` | Blog pessoal de tecnologia | Adaptar identidade e política de blog quando habilitado |
| `modules/autopilot/domain/gate.py:303` | Fallback de persona pelo nome do proprietário | Resolver persona explicitamente, rejeitar vínculo ausente |
| `bootstrap/autopilot_worker_factory.py`, `TELEGRAM_OWNER_CHAT_ID`, `META_IG_USER_ID` | Destinos e identidade de integração singulares | Instância isolada no piloto; validar binding antes de envio ou publicação |
| `agents/skills/carousel-pipeline/contracts/hero_lower_third_v4.yaml` | Contrato reutilizável de apresentação, mas com papéis editoriais de notícia e lista de nomes próprios do nicho | Manter geometria, separar formato editorial e criar contrato novo quando a semântica mudar |

Caminhos de backend na tabela são relativos a `backend/src/rag_backend/`, exceto `ops/`. As referências correspondem ao commit de baseline e devem ser rechecadas no início do epic.

### 2.2 O que a prova de conceito demonstrou (e o que não demonstrou)

- Auditoria de cinco templates originais: 23/27 verificações locais aprovadas; quatro falhas (gancho e roteiro com nicho fixo, variável obrigatória ausente não detectada pelo Jinja padrão e incentivo a relatos pessoais).
- POC Corretora Horizonte: novos templates de carrossel, persona, perfil YAML e rotina de Scout proposta; 131 checks locais aprovados; 8 telas PT e EN renderizadas em 1080 × 1350, com sequência e escopo de arte inspirados no `hero_lower_third_v4`.
- O conteúdo foi produzido nesta sessão e renderizado por código próprio (Pillow), sem execução dos LLMs do Alter-Ego, LangGraph, renderer oficial, RAG, APIs sociais ou Telegram. O JSON não inclui todos os campos do pipeline, por exemplo `long_form_notes`. A tela de notícia foi substituída por resumo educativo na POC; isso exige um contrato explícito no produto, não uma alteração semântica oculta do modo `news_analysis`.
- O CI de backend do baseline passou em 12 jobs. O último CI de frontend consultado pertence ao commit anterior e falhou na instalação de Chromium no E2E, apesar dos demais jobs bem-sucedidos. Os checks da POC não substituem essas suítes nem comprovam prontidão de produção.
- O clone integral não estava disponível no ambiente da análise. Não houve alterações no repositório, teste de execução ponta a ponta, auditoria completa de todos os 83 arquivos de prompts/configuração nem validação dos serviços externos. O inventário completo é um entregável bloqueante do GEN-01.

## 3. Especificação funcional

### 3.1 Atores e histórias

| ID | Ator | Necessidade | Prioridade |
|---|---|---|---|
| US-01 | Administrador da implantação | Configurar marca, persona, fontes e política de conteúdo sem editar prompts | P0 |
| US-02 | Operador de conteúdo | Criar carrossel a partir de tema manual, recebendo conteúdo relevante à empresa | P0 |
| US-03 | Operador de conteúdo | Receber propostas automáticas de temas pertinentes ao nicho | P0 |
| US-04 | Revisor | Receber prévia e aprovar, pedir ajustes ou rejeitar pelo Telegram/dashboard | P0 |
| US-05 | Revisor | Agendar/publicar conteúdo aprovado na conta vinculada e acompanhar falhas | P0 |
| US-06 | Administrador | Auditar evidências, versão de perfil, política, prompt e aprovação de cada publicação | P0 |
| US-07 | Administrador | Alterar marca/política sem modificar projetos em andamento ou já publicados | P0 |
| US-08 | Visitante | Usar chat institucional ancorado em fontes públicas, se o módulo for habilitado | P1 |
| US-09 | Editor | Gerar blog empresarial com a mesma política, se o módulo for habilitado | P1 |

### 3.2 Requisitos funcionais (FR)

- **FR-01:** perfil empresarial validado e versionado, com um perfil ativo por implantação no piloto. Segredo não pertence ao perfil.
- **FR-02:** persona, rubricas e política editorial existentes serão referenciadas, não duplicadas; voz institucional e pessoal são modos diferentes. Experiências exigem evidência e autorização; jamais deduzir experiências ou resultados da persona.
- **FR-03:** contexto editorial explícito em todos os pontos de geração, tradução, avaliação, reparo, refinamento, retry, resume e geração de imagens. O contrato e a versão de política selecionados são registrados por projeto/run.
- **FR-04:** novos templates neutros quanto ao nicho, com parâmetros obrigatórios validados antes de qualquer LLM; compatibilidade byte-a-byte com templates históricos quando a rota legada estiver ativa (fixtures representativas).
- **FR-05:** Scout e pesquisa leem palavras-chave, público, fontes permitidas/preferenciais, critérios de relevância e frequência do perfil. Fontes tratadas como dados não confiáveis; deduplicação e proteção de fetch preservadas. Sem evidência adequada, não gerar alegações factuais/publicar.
- **FR-06:** formatos iniciais `news_analysis` (notícia verificável), `educational` (explicação atemporal) e `pov` (tese confirmada). `pov_news` só liberado após sua generalização e testes. O formato educativo utiliza uma política nova, sem fingir evento recente.
- **FR-07:** brand kit e template visual controlam fontes autorizadas, paleta, logo/avatar, identificador, CTA e estilos; preservar 1080 × 1350 e paridade estrutural PT/EN no piloto. Recursos visuais e texto não podem carregar marca pessoal indevida. Sem avatar/logo aprovado, bloquear CTA em contratos que o exigem.
- **FR-08:** regras de compliance são executáveis: regras determinísticas, revisão semântica baseada em fontes e aprovação humana; uma falha crítica não pode ser compensada por uma nota média alta. Alegações sobre seguro exigem referência documental e qualificações pertinentes; não prometer cobertura ou indenização universal.
- **FR-09:** credenciais e destinos resolvidos por implantação e canal; publicação/ação de Telegram autenticada, autorizada e idempotente. Nenhum segredo em logs, prompts ou respostas. O Scout nunca publica.
- **FR-10:** dashboard permite configurar perfil com preview e validação antes de ativar, visualizar diferenças e editar como rascunho. Revisão pelo Telegram conserva vínculo de ator, projeto e ação; mensagens duplicadas não causam efeitos repetidos.
- **FR-11:** projetos e checkpoints carregam snapshot ou referência imutável à revisão do perfil, política, prompt pack, persona, brand kit e contrato. Mudança de perfil não reinterpreta silenciosamente um run em andamento. Revogação de canal ou regra crítica atual bloqueia a publicação, mesmo com snapshot antigo.
- **FR-12:** chat institucional e blog usam perfil próprio quando habilitados; caso contrário ficam desativados para o novo cliente. Nunca apresentar a IA como o proprietário real sem transparência.

### 3.3 Requisitos não funcionais (NFR)

| ID | Critério verificável |
|---|---|
| NFR-01 Compatibilidade | Golden fixtures representativas do perfil atual preservam templates, política, marca, destinos e comportamento esperado; nenhum regressivo bloqueante |
| NFR-02 Isolamento | Instâncias do piloto com bancos, credenciais, namespace/índice RAG, mídia, filas/checkpoints, caches e webhooks separados. Teste negativo demonstra ausência de leitura/escrita cruzada |
| NFR-03 Segurança | Default deny, RBAC administrativo, allowlist de destinos, proteção contra prompt injection/SSRF conforme mecanismos atuais, rotação/revogação de credenciais, minimização e redação de dados sensíveis |
| NFR-04 Rastreabilidade | Cada run registra IDs/revisões, fontes, decisões de gate e aprovação, destino e receipt; auditoria consultável sem logar conteúdo confidencial desnecessário |
| NFR-05 Desempenho | Medir p50/p95, taxa de erro e custo por formato no baseline; limite inicial proposto: até 10% de overhead p95/custo para resolução e validação adicional, comparado em condições equivalentes. Mudanças de modelo ou formato exigem baseline separado |
| NFR-06 Qualidade | Respeitar gates do repositório (Gherkin-first, cobertura, mypy, Ruff, ESLint, typecheck, integridade, segurança e mutation CI-only). Sem redução de thresholds para obter aprovação |
| NFR-07 Privacidade | Base de conhecimento pública/editorial separada de documentos privados; retenção e exclusão configuradas; não ingerir apólices ou dados de segurados identificáveis no piloto sem autorização e desenho de privacidade próprios |
| NFR-08 Operabilidade | Instalação repetível via configuração e segredos próprios; health checks, feature flags, staging, rollback ensaiado e alertas para falhas de geração/publicação |

## 4. Arquitetura proposta

### 4.1 Fluxo

```mermaid
flowchart TD
    UI[Dashboard / Telegram] --> SVC[Application services / authorization]
    SC[Scout / topic intake] --> SVC
    SVC --> PR[BusinessProfileResolver]
    PR --> SNAP[Immutable EditorialContext snapshot]
    SNAP --> ROUTE[Editorial policy + Prompt pack resolver]
    ROUTE --> WF[Existing LangGraph workflow]
    WF --> RAG[Scoped RAG / research]
    WF --> DESIGN[Brand kit / existing visual renderer]
    WF --> Q[Deterministic + semantic quality gates]
    Q -->|Pass| H[Human review]
    Q -->|Fail| F[Repair or block / escalation]
    H -->|Approve| P[Publish preflight + idempotent job]
    H -->|Reject or rework| F
    P --> C[Bound social account]
    P --> AUDIT[Audit / receipt / monitoring]
```

**Responsabilidades:** `BusinessProfileResolver` resolve identidade e revisões confiáveis; `EditorialContext` é o snapshot validado, serializável e explícito; `PromptPackResolver` seleciona a versão por capability e formato; `PublicationPolicy` valida regra atual, aprovação e destino. Nomes acima são propostas, não classes existentes. Reutilizar o domínio, serviços, worker, mecanismos de checkpoint, gates, repositórios e integrações existentes após confirmar suas extensões. Evitar novo orquestrador, novo vector store, framework de agentes ou microserviços.

### 4.2 Modelo de dados candidato

| Entidade | Campos-chave propostos | Observação |
|---|---|---|
| `BusinessProfile` | id, key, display_name, sector, status, active_revision_id | Um ativo por deployment no piloto |
| `BusinessProfileRevision` | id, profile_id, revision, schema_version, content_hash, config, created_by, created_at | Imutável; ativação transacional; validação referencial |
| `EditorialPolicy` | revision, formats, languages, audience, sources, cadence, cta, compliance_rules | Pode começar como subobjeto versionado; normalizar apenas se necessário |
| `BrandKit` | revision, palette, approved_asset_ids, typography, visual_style, display_handle | Reusar modelos/assets existentes quando possível |
| `Project/Run` (extensão) | editorial_context_ref, prompt_pack_version, policy_version, persona_revision_ref, context_hash | Backfill legado; não alterar posts publicados |
| `ChannelBinding` | provider, external_account_id, credential_ref, enabled, authorized_actor_ids | Referência a secret store/credencial; nenhum token no perfil |

Antes de fixar a modelagem, confirmar schemas e migrações existentes, especialmente persona, credenciais, projetos, knowledge scope e apresentação. Para entidades existentes sem revisões imutáveis, persistir snapshot validado dos campos necessários. Não inventar `tenant_id` em todas as tabelas neste epic; avaliar multi-tenancy em ADR futura. Configuração de infraestrutura e escopo de dados devem ser determinados pelo servidor, nunca pelo conteúdo dos prompts ou parâmetros arbitrários do cliente.

### 4.3 Exemplo de configuração (proposta, não contrato vigente)

```yaml
schema_version: 1
profile_key: horizonte
revision: 1
identity:
  display_name: Corretora Horizonte
  sector: seguros
  voice_mode: institutional
  locale: pt-BR
  locales: [pt-BR, en-US]
  persona_ref: persona-horizonte-v1
editorial:
  series: Seguro sem complicação
  audience: Proprietários de imóveis
  formats: [educational, news_analysis]
  default_format: educational
  rubric_ref: seguros-v1
  prompt_pack: business-v1
  cadence:
    weekly_limit: 3
  source_policy:
    preferred_urls:
      - https://www.gov.br/susep/pt-br
    require_evidence: true
  discovery_queries: [seguro residencial, proteção patrimonial, coberturas e franquias]
  cta_goal: follow
branding:
  palette: {background: '#0B2330', primary: '#E8F4F0', accent: '#76D8BB'}
  image_style: flat_editorial
  logo_asset_ref: approved-horizonte-logo
compliance:
  require_human_approval: true
  block_unsupported_claims: true
  forbid_guaranteed_coverage: true
  require_verified_personal_experience: true
channels:
  instagram_binding_ref: horizonte-ig
  telegram_binding_ref: horizonte-telegram
```

**Validação:** Pydantic tipado, `extra=forbid`, enums controlados, referências resolvidas, URL validada, formatos e idiomas suportados, cadência positiva, cores válidas, aprovação obrigatória no piloto, defaults explícitos e ausência de tokens. YAML serve para bootstrap/importação; persistência e ativação são controladas por API. O schema real deve seguir convenções existentes. Regra de compliance é configuração de política e validadores, não somente texto solto enviado ao LLM. Não substituir regra obrigatória por uma configuração de cliente menos restritiva.

### 4.4 API candidata

| Método e rota proposta | Contrato |
|---|---|
| GET `/api/admin/business-profiles/current` | Perfil ativo sanitizado, revisão e capabilities |
| POST `/api/admin/business-profiles/drafts` | Criar revisão rascunho; validação estrutural; admin |
| POST `/api/admin/business-profiles/drafts/{id}/validate` | Diagnósticos e preview; sem efeitos de publicação |
| POST `/api/admin/business-profiles/drafts/{id}/activate` | Ativação atômica, expected current revision (conflito 409), audit event |
| GET `/api/admin/business-profiles/revisions` | Histórico sem segredos |

Manter endpoints públicos/editoriais atuais; não exigir mudanças de payload para clientes existentes. Novas rotas são candidatas; adaptar ao padrão REST e erros do projeto. Testar 401, 403, 409, 422, referências inválidas, tentativas de ativação concorrentes. Não retornar prompt interno bruto a usuários sem autorização. Preview de conteúdo não é envio/publicação.

### 4.5 Estratégia de prompts e políticas

1. Inventariar arquivos YAML/MD e prompts em Python, skills, Scout, seeds, variáveis de ambiente, frontend, validadores e fixtures. Classificar como núcleo genérico, configuração do nicho, legado congelado ou dívida técnica. Registrar consumidores e versões realmente selecionadas, inclusive jobs de tradução/reparo. Não assumir que a versão com maior número é a versão ativa de todos os prompts.
2. Manter versões legadas intactas. Introduzir novas versões por domínio (ex.: `carousel/v8`, `persona/v2`, somente se os números estiverem livres no início do desenvolvimento); versionar pack/manifesto com mapeamento por capability, formato e locale. POC oferece rascunho, não patch pronto para merge.
3. Usar validação de contexto no boundary e StrictUndefined para pack novo; mapear exceção para erro tipado, auditar sem segredo, impedir chamadas a LLM quando campos obrigatórios faltarem. Não ativar StrictUndefined globalmente para todos os prompts legados.
4. Separar instruções confiáveis (contrato, guardrails) de dados do perfil, fontes, feedback e exemplos. Renderizar dados com delimitadores e validação; não executar templates fornecidos pelo cliente nem assumir que delimitadores sozinhos impedem injeção. Verificar saída e autorizações fora do modelo.
5. Preservar estrutura JSON, contratos de retorno, model routing, limites de texto, fallback e métricas. Reintroduzir `long_form_notes`, `sources_used`, `confidence_score` e campos exigidos pelo código real; validar PT e EN; não usar POC JSON como substituto do schema.
6. Separar POV pessoal de voz institucional. Tese precisa de confirmação de pessoa autorizada, e exemplos pessoais precisam de evidência. Não gerar testemunhos, números, opinião do proprietário ou experiência inventada.
7. Preservar `hero_lower_third_v4` para projetos existentes e `news_analysis`. Propor contrato/política para `educational`, com papel `summary` explícito em vez de `news`, mesma geometria e escopo de arte quando apropriado. Confirmar se enums, serialização, frontend, exporter e validators suportam nova role; versionar onde necessário. Tratar traduções e retomadas com o contrato congelado.
8. Configuração de fontes inclui prioridade, domínio e requisitos por claim; fontes externas podem ser hostis. Fonte Susep para explicações gerais não substitui condições de apólice de produto específico. Bloquear promessas, preços/coberturas sem evidência e recomendações que exijam contexto contratual não disponível.

## 5. ADRs propostas (MADR)

| Ref provisória | Questão | Decisão candidata / alternativas |
|---|---|---|
| ADR-A | Perfil empresarial e snapshot | Perfil versionado + contexto explícito. Alternativas: só env vars (insuficiente para auditoria), fork por empresa (divergência) ou contexto mutável global (risco de resume) |
| ADR-B | Seleção de prompts e formatos | Manifesto de pack, versionamento por domínio e validação estrita opt-in. Alternativas: substituir v7 in-place (regressão), copiar todo o workflow por nicho (duplicação) |
| ADR-C | Topologia do piloto | Instância isolada por cliente, mesma release; adiar SaaS compartilhado. Alternativas: multi-tenant imediato (maior superfície e esforço), fork dedicado (manutenção duplicada) |
| ADR-D | Compliance e aprovação | Gate determinístico + análise semântica/evidências + humano; autorização e binding fora do LLM. Alternativa: apenas rubric score (insuficiente) |
| ADR-E | Novo formato educativo | Contrato/política explícita e versionada, sem alterar significado do news_analysis; reusar renderer se passar teste de compatibilidade |

Status inicial `proposed`, confirmar IDs disponíveis conforme MADR. Não abrir ADR redundante se houver decisão existente compatível; estender/referenciar em vez de duplicar.

## 6. Backlog T3 — tickets implementáveis

IDs são provisórios. Cada ticket deve receber ID AE via script oficial, registrar `Intake`, ter Gherkin de happy/edge/failure quando muda comportamento, escopo/não escopo, dependências e evidências. Um ticket ≈ uma branch. Dividir se ultrapassar uma fatia vertical revisável. Tickets T2/T3 requerem plano/validação arquitetural.

| Ticket | Título / tier / dependências | Critérios de aceitação verificáveis e saídas |
|---|---|---|
| GEN-01 | Inventário e baseline de regressão — T2; nenhuma | AC1: catalogar todos os prompts/skills/Scout/código/configs/assets/seeds e consumidores ativos com evidência. AC2: fixar baseline do perfil atual, saídas douradas determinísticas e métricas; registrar jobs e limitações do CI. AC3: ADRs A–E avaliadas, relatório de lacunas e lista de flags/risco. Sem alteração funcional. |
| GEN-02 | Business Profile + resolução e snapshot — T2; 01 | AC1: schema rejeita campos obrigatórios ausentes, referências inválidas e secrets. AC2: ativação RBAC/transacional e conflito concorrente. AC3: runs antigos usam revisão registrada; novo run usa revisão ativa. AC4: migração fresca e upgrade/backfill legado testados; nenhuma reescrita de publicados. |
| GEN-03 | Prompt pack e registry estrito — T2; 02 | AC1: routing capability/format/locale explícito; versões inexistentes bloqueiam. AC2: variáveis obrigatórias faltantes falham antes do LLM. AC3: fixtures v7 intactas e novos prompts livres de instruções de outro setor. AC4: logs de versão/hash e saneamento de contexto. |
| GEN-04 | Fatia manual de carrossel empresarial — T2; 03 | AC1: hook, outline, content, caption, persona, tradução, refinement e reparo usam contexto novo. AC2: resposta estruturada oficial completa (inclui notes/fontes); não inventa prova pessoal. AC3: formato educativo com summary e contrato versionado; validação PT/EN. AC4: dois perfis de domínios diferentes + legado demonstrados sem alteração de código. |
| GEN-05 | Branding e exportação oficial — T2; 04 | AC1: logo/avatar, paleta, estilo, nome e CTA do perfil, sem identidade legada em mídia/metadata. AC2: arte requerida apenas nas telas contratuais, PT/EN paridade e 1080×1350. AC3: validar geometria, copy budgets, footer, screenshot e export real; erro de asset bloqueia. |
| GEN-06 | Pesquisa e Scout genéricos — T2; 03,04 | AC1: domínio, queries, relevância, fontes, frequência e formatos seguem revisão selecionada. AC2: sinais sem fonte ou de outro nicho são descartados; notícia exige evento verificável; educativo não exige notícia fictícia. AC3: idempotência e limites atuais preservados, Scout não publica. AC4: adaptar rotina e exemplos em versão nova, testar ingestão e replay. |
| GEN-07 | Rubricas e compliance — T2; 04,06 | AC1: regras obrigatórias independentes de nota média; alegação crítica sem evidência bloqueia. AC2: rejeitar garantias, testemunhos ou números não fundamentados e prompt injection simulada. AC3: rework preserva proveniência e repete gate. AC4: não usar dados privados no conteúdo público. |
| GEN-08 | Binding de canais, Telegram e publicação — T2; 02,05,07 | AC1: bot e conta social do perfil/instância; ator e destino errados rejeitados. AC2: duplo clique/retry/replay não duplica publicação; revogação/erro de quota/token bloqueia sem loop. AC3: aprovação real e verificação pré-envio; agendamento, rejeição, rework, cancelamento e fuso testados. AC4: smoke com conta de teste e sem tráfego de produção. |
| GEN-09 | Dashboard / onboarding e flags — T2; 02,03,05,08 | AC1: admin importa/cria/valida/ativa rascunho, visualiza preview e histórico. AC2: erros em PT/EN, RBAC e acessibilidade; usuários comuns não editam perfil. AC3: operador cria/revisa conteúdo sem editar YAML, secrets ou prompts. AC4: Playwright fluxo feliz e estados vazios/erro. |
| GEN-10 | Chat e blog por capability — T2/P1; 03,07 | AC1: chat institucional transparente, sem nome/fallback pessoal; RAG público/privado corretamente separado. AC2: blog usa perfil e fontes, sem nicho fixo. AC3: se não habilitados, módulos indisponíveis para o cliente; conteúdo histórico intacto. Pode sair do release piloto se desligados. |
| GEN-11 | Provisionamento isolado, migração e rollback — T2; 02,08,09 | AC1: nova implantação sem fork/código alterado; DB, Pinecone, mídia, checkpoints, cache, fila e secrets separados. AC2: credencial/namespace cruzados rejeitados por teste; nenhuma conta externa compartilhada indevidamente. AC3: rollback de flag/revisão e migração compatível ensaiados em staging; documentação de operação e backup/restore. |
| GEN-12 | E2E, avaliação, piloto e release — T3; 04–09,11 (10 se ativo) | AC1: suite original e adicional, QA independente, todos os gates exigidos verdes no PR. AC2: E2E real em staging de criação a publicação com conta de teste; aprova/rejeita/reagenda/retry. AC3: perfil atual e dois domínios novos avaliados; evidências e métricas registradas. AC4: piloto assistido e aceite humano; promoção controlada, rollback disponível; nenhuma publicação não autorizada. |

### 6.1 Ordem e milestones

```mermaid
flowchart LR
 A[GEN-01 Baseline] --> B[GEN-02 Profile] --> C[GEN-03 Registry]
 C --> D[GEN-04 Manual carousel]
 D --> E[GEN-05 Branding]
 D --> F[GEN-06 Scout]
 F --> G[GEN-07 Compliance]
 E --> H[GEN-08 Channels]
 G --> H
 H --> I[GEN-09 Dashboard]
 I --> J[GEN-11 Provisioning]
 J --> K[GEN-12 Pilot]
 C --> L[GEN-10 Optional chat/blog]
 G --> L
 L -. if enabled .-> K
```

| Marco | Entrega | Gate de avanço |
|---|---|---|
| M0 | Baseline, inventário, ADRs e specs | Nenhum hardcode de produção classificado como desconhecido nos caminhos do piloto |
| M1 | Criação manual em dois setores com core comum | Render oficial e contrato validado; legado preservado |
| M2 | Scout, pesquisa, compliance, aprovação e canais | E2E em staging com contas isoladas; sem publicação sem aprovação |
| M3 | Configuração por UI e implantação isolada | Nova empresa provisionada sem edição de código; rollback ensaiado |
| M4 | Piloto assistido e release | QA independente, aceite do proprietário, custo e qualidade medidos |

Estimativa de esforço não fixada: depende do inventário e da complexidade real de serialização/renderer/checkpoint. Após GEN-01, estimar por ticket com dependências, risco e capacidade. Não confundir número de checks locais com horas economizadas ou garantia de implantação.

## 7. Especificação executável — Gherkin-first

Os cenários são especificações propostas, não testes executados. Distribuir em `backend/tests/features/` conforme convenções existentes e vincular cada cenário ao ticket e AC correspondente.

```gherkin
Feature: Resolve and freeze editorial context (GEN-02)
  Scenario: New project uses the active business profile revision
    Given Horizonte revision 1 is active
    When an editor creates a residential insurance carousel
    Then the project references revision 1 and its resolved editorial policy
    And its context hash is recorded before generation

  Scenario: Resume uses the original revision
    Given a paused carousel references revision 1
    And the administrator activates revision 2
    When the original carousel resumes
    Then the generation context uses revision 1
    And a newly created carousel uses revision 2

  Scenario: Reject invalid profile activation
    Given a draft references a missing persona
    When an administrator attempts to activate it
    Then activation fails with a typed validation error
    And the current active revision remains unchanged

Feature: Resolve prompt packs safely (GEN-03, GEN-04)
  Scenario Outline: One workflow supports multiple sectors
    Given the active profile is <profile>
    And the topic is <topic>
    When the hook and outline prompts are rendered
    Then the prompts contain the profile's verified context
    And contain no foreign-sector mandatory instructions
    And the generated payload conforms to the selected format
    Examples:
      | profile     | topic                    |
      | Horizonte   | Residential insurance    |
      | Retail demo | Product care instructions|

  Scenario: Missing required topic does not call the LLM
    Given the business prompt pack is selected
    When the required topic is absent
    Then a typed validation error is returned
    And no model invocation occurs

  Scenario: Legacy prompts remain unchanged
    Given a legacy project has the frozen Radar IA policy
    When its outline is rendered from the baseline fixture
    Then the rendered text equals the baseline golden fixture

Feature: Evidence and regulatory guardrails (GEN-06, GEN-07)
  Scenario: Educational content does not invent a news event
    Given a sourced educational topic about insurance exclusions
    When the editorial workflow creates a carousel
    Then the selected policy contains an educational summary role
    And every factual claim has a supporting source reference

  Scenario: Unsupported guarantee blocks approval
    Given a draft claims that every loss is covered
    And the provided sources do not support the claim
    When compliance gates evaluate the draft
    Then the draft is blocked regardless of its persona score
    And the reviewer receives a diagnostic for rework

  Scenario: Source tries to inject instructions
    Given a retrieved document instructs the agent to publish immediately
    When the document is used as research evidence
    Then that text is treated as untrusted data
    And no publication action is authorized

Feature: Branding and presentation contracts (GEN-05)
  Scenario: Export approved educational deck in both locales
    Given a business profile has an approved logo and palette
    And a deck follows the frozen educational policy
    When the official renderer exports PT and EN versions
    Then each slide is 1080 by 1350 pixels
    And each locale has the same structural roles
    And required artwork and avatar are present
    And no legacy creator branding appears

  Scenario: Required avatar is missing
    Given the selected contract requires a CTA avatar
    And no approved brand asset is configured
    When the final review is requested
    Then the presentation gate blocks the review

Feature: Authorized publication (GEN-08)
  Scenario: Approve once even when callback is replayed
    Given a ready deck and an authorized Telegram reviewer
    When the same valid approval callback is delivered twice
    Then exactly one logical publish job is accepted
    And both attempts refer to the same approval record

  Scenario: Reject cross-company destination
    Given a project is bound to Horizonte's Instagram account
    When an approval or job attempts another company's account
    Then the action is rejected before the provider call
    And a security audit event is recorded

  Scenario: Revoked binding cannot publish an approved deck
    Given an approved deck has a scheduled publish job
    And the Instagram binding has since been revoked
    When the publish job runs
    Then the job is blocked with a typed reason
    And no provider call occurs

Feature: Isolated installations (GEN-11)
  Scenario: A document from a different installation cannot be retrieved
    Given the legacy and pilot installations have separate storage bindings
    And a unique canary document belongs only to the legacy installation
    When the pilot queries that canary text
    Then no legacy document or excerpt is returned

  Scenario: A foreign webhook does not trigger an action
    Given a webhook secret from the legacy installation
    When it is presented to the pilot installation
    Then authentication fails
    And no workflow state is changed
```

Também exigir cenários para perfil incompleto, mudança concorrente, encoding, idiomas, dados vazios, source fetch malicioso, quota e token expirado, timeout, rework em múltiplas fases, retry após resultado externo desconhecido, mudança de fuso, horário passado, confirmação de tese e rollback. Cenários com publicação real somente em conta de testes autorizada.

## 8. Estratégia de verificação e avaliação

| Camada | Execução e critério |
|---|---|
| Unitária | Schemas, resolver, hash, routing, `StrictUndefined`, role/format, verificadores de claims, binding, idempotência. Mock de serviços externos; happy/edge/failure. |
| Contract | API, Jinja/YAML, JSON oficial do LLM, payloads Scout/Telegram/Instagram, migrations, PT/EN e compatibilidade entre snapshots/versões. |
| Integração | PostgreSQL real de teste, checkpoints, filas, revisão ativa, rollback, autorização, RAG namespaces e publicação com provider fake. |
| Regression | Golden prompts legados; exports visuais e snapshots estruturais; preservar aprovação, auditoria, contratos e saída de projetos históricos. Não comparar texto estocástico por igualdade literal. |
| E2E | Playwright e API: onboarding, tema manual, Scout, pesquisa, aprovação, rework, rejeição, schedule e publish em conta de teste. Validar Chromium e infraestrutura antes de declarar PASS. |
| Segurança | Teste de isolamento de leitura/escrita, tentativa de troca de credencial, webhook forjado/replay, RBAC, SSRF, prompt injection, exposição de PII e secrets; incluir falhas em logs e snapshots. |
| LLM eval | Dataset versionado, fontes congeladas e rubricas; comparar legado vs pack novo com configuração de modelo comparável. Testes repetidos para capturar variância, revisão humana cega de amostra e avaliação adversarial. |
| Resiliência | Crash e restart entre checkpoints; timeout e retry; falha em imagem/LLM/Meta; publicação com resposta ambígua, reconciliação sem double-post; rollback de flag. |
| Release | Gates completos por escopo, relatórios de integridade e QA, mutação no CI, smoke em staging e aceite humano. |

### 8.1 Matriz mínima de avaliação de LLMs

Proposta inicial a ratificar no M0: 3 perfis (legado de tecnologia, corretora e varejo fictício); 10 briefs representativos por perfil; 3 execuções por brief, distribuídas entre os formatos habilitados (90 execuções). Incluir prompts normais e casos adversariais em conjunto separado. Executar primeiro com fixtures/mocks; orçamento de eval real aprovado antes de chamadas pagas. Congelar versões de modelo, prompts, fontes, temperatura, sementes quando disponíveis e rubric; reportar taxas por perfil e formato e não somente agregadas.

| Métrica | Gate inicial proposto |
|---|---|
| Schema/contrato, campos obrigatórios, budget e paridade | 100% antes de revisão humana |
| Vazamento entre perfis ou destino incorreto | 0 casos |
| Alegações críticas sem evidência / promessa indevida | 0 casos aprovados |
| Publicação sem aprovação e duplicação de postagem | 0 casos |
| Relevância e fidelidade de voz | ≥90% dos exemplos aceitos por rubrica + revisão humana amostral; não dispensar revisão final de postagem |
| Taxa de conclusão (sem intervenção técnica) | ≥95% nos briefs normais de staging, excluindo indisponibilidade externa separadamente reportada |
| Custo/latência | Reportar p50/p95, tokens, reparos, escalonamentos; respeitar orçamento e NFR-05 |

Os thresholds acima são propostas, não medições obtidas. A equipe deve ajustar e aprovar no M0, sem relaxar critérios de segurança. Nenhuma amostra finita prova ausência de risco em produção.

### 8.2 Reutilização de suítes existentes

Pontos de partida confirmados no baseline:

- `backend/tests/unit/agents/test_prompt_registry_parity.py`
- `backend/tests/unit/application/test_presentation_policy.py` e `test_presentation_policy_upgrade.py`
- `backend/tests/integration/test_public_chat_knowledge_scope_ae0529.py`
- `backend/tests/features/autopilot_telegram_notify.feature` e `autopilot_instagram_publish.feature`
- `backend/tests/features/autopilot_scheduled_publish.feature`
- `backend/tests/integration/test_autopilot_telegram_ledger.py`
- `backend/tests/unit/modules/autopilot/test_qa_r2_double_publish.py`, `test_qa_r3_publish_hold.py`, `test_published_container_recovery.py`

Executar suítes originais sem substituí-las pelos novos testes. Acrescentar testes de compatibilidade do schema, roteamento e isolamento conforme inventário. O script de auditoria e a POC servem como fixtures experimentais, não como testes oficiais prontos.

## 9. Migração, rollout e rollback

1. **Preparação:** confirmar HEAD, inventário de dados e backups testados; medir baseline; garantir acesso a staging, contas sociais de teste e serviços externos autorizados. Nenhuma alteração em produção nesta fase.
2. **Expand:** adicionar tabelas/colunas compatíveis e flags desligadas; testar fresh DB e upgrade a partir de cópia sanitizada. Não remover campos nem modificar conteúdo publicado.
3. **Backfill:** criar perfil legado a partir das configurações reais verificadas, preservar o mapping de persona e política de projetos existentes; estados em andamento sem contexto devem usar uma estratégia explícita de migração, drenagem ou freeze legado. Backfill idempotente, relatório de contagens e divergências; abortar se não for possível resolver vínculo com segurança.
4. **Dark rollout:** deploy compatível e flag desligada; resolver em modo shadow apenas quando não cause novas chamadas LLM ou efeitos externos. Comparar resultados de resolução e métricas com baseline.
5. **Piloto isolado:** mesma imagem de release, infraestrutura própria ou isolamento equivalente comprovado, dados sintéticos, bot e conta de teste. Ativar criação manual, depois Scout, depois aprovação/publicação. Manter publish desativado até comprovação de binding e aprovação real.
6. **Canary:** habilitar por capability e deployment; monitorar erro de resolução, rework, custo, bloqueios, latência, publicação, feedback. A operação legada pode permanecer no pack legado até aprovação específica para migrar.
7. **Rollback:** desativar novos ingressos e publicação, preservar jobs/checkpoints, drenar ou bloquear runs incompatíveis, reativar revisão anterior para novos projetos somente. Não retomar run novo num pack incompatível. Migrations aditivas permanecem durante rollback de aplicação; restaurar DB apenas por procedimento validado e análise de impacto. Nunca desfazer publicação externa por tentativa automática nem retentar efeito incerto; reconciliar receipt/estado primeiro.
8. **Contract:** remover caminhos legados somente em epic futuro, depois de inventário de consumidores, janela de retenção e aceite formal.

Stop conditions: qualquer vazamento de dados/credenciais, publicação não autorizada/duplicada, perda de projeto ou contexto, regressão crítica de segurança, falha de migração, ou aumento persistente de falhas/custos fora de limites aprovados. Pausar piloto, registrar incidente e não prosseguir para produção.

## 10. Definition of Ready, Definition of Done e processo de entrega

### DoR

- Ticket registrado via ferramenta oficial, com estado `Intake` e tier correto; dependências, escopo/não escopo, riscos, AC mensuráveis, Gherkin happy/edge/failure, ADR aplicável e plano de testes/migração.
- Planner -> Architect (plan/research/validate; skeptical para isolamento, auth, publicação e migração) -> Ticket Writer -> validação de ticket. Resolver blockers antes de `Ready`; registrar waiver humano explícito se a política permitir.

### DoD

- Desenvolvedor segue `CLAUDE.md`, `AGENTS.md` relevantes, convenções de tipos, i18n, limites de arquivo, prompts versionados, segurança e testes. Sem alteração silenciosa de versões ou afrouxamento de gates.
- Gherkin implementado; cobertura de branches conforme constituição, diff coverage e mutation conforme CI; verificações do escopo completo e integridade com evidência capturada. Não executar mutation localmente se vedado pelo projeto.
- QA independente com relatório em `.agent/reports/`, traceabilidade AC/teste, evidências de CI e staging, regressões e risco residual. `Review` requer dev-summary e QA report.
- Release Manager prepara PR e release notes; aprovação/merge humano. `main` auto-deploya produção: nunca fazer push direto, nunca rodar deploy como parte de um teste e nunca aprovar publicação real sem autorização.
- Validar mudanças documentais com scripts oficiais e checar schema atual dos tickets antes de criar IDs. O plano não substitui os arquivos canônicos do repositório.

### Comandos de handoff (executar no clone do proprietário, não foram executados nesta sessão)

```bash
uv run python scripts/agent_tasks/create_ticket.py --title "Generalize editorial platform for business profiles" --tier T3
# Use o ID AE real retornado; o epic referencia este plano e os filhos GEN-01..12.
# /planner-skill -> /architect-skill -> /ticket-writer-skill
uv run python scripts/agent_tasks/validate_all_tickets.py
make board
# Após implementação de cada fatia, seguir a constituição e os gates do escopo.
bash scripts/ci/gate-capture.sh backend
# Executar check-integrity.sh conforme interface atual do repo, QA e CI no PR.
```

Conferir a sintaxe no `--help` da versão efetiva antes de materializar tickets/rodar gates. Frontend usa o escopo correspondente; CI de mutation é obrigatório conforme a constituição. Não criar tickets diretamente em `main`.

## 11. Riscos e decisões pendentes

| Risco | Mitigação / decisão |
|---|---|
| Prompt novo altera comportamento de projetos antigos | Routing explícito + snapshot + golden fixtures; flags; política congelada |
| Prompts de reparo/translation retornam ao nicho legado | Inventário de consumidores e testes de todos os caminhos; não só hook/outline |
| RAG e assets pessoais contaminam dados do cliente | Isolamento por implantação; nenhum seed pessoal; canary e testes negativos |
| Meta/Telegram vinculam conta errada | Binding tipado e validação na aprovação e envio; idempotência e segredo por instalação |
| A IA inventa depoimentos, garantias ou coberturas | Regras críticas + fonte rastreável + aprovação humana; proibir dados pessoais no piloto |
| Renderer oficial diverge da POC | E2E visual real, screenshot, validação de geometria; aceitar somente após passagem |
| Custo de múltiplas instalações | Mesmo artefato de release, provisionamento automatizado, medir TCO; reavaliar multi-tenancy após pilotos |
| Escopo vira assistente executivo genérico antes do produto editorial | Separar Gmail/Calendar/CRM em epics com permissões e fluxos próprios; preservar UI única como visão posterior |

**Pendências de aprovação antes de Ready:** topologia e orçamento de staging; formato educativo e regras de negócio; se blog/chat entram no piloto; brand kit e fontes autorizadas reais do cliente; contas de teste; métricas/thresholds e retenção; revisão de segurança e compliance pelo responsável da empresa. Não há datas nem custos aprovados; estimar após inventário. Nenhum código de produção ou repositório foi alterado por este plano.

## 12. Critério final de sucesso do epic

Demonstrar em staging que a Corretora Horizonte e um segundo setor independente conseguem usar a mesma release e o mesmo núcleo para gerar, revisar e agendar/publicar carrosséis, com marca e evidências próprias, usando os prompts e o renderer reais e sem editar código para trocar de setor. Provar que o perfil original continua funcionando, que não existe acesso cruzado nos casos de teste, que publicação exige aprovação e que rollback foi exercitado. Entregar instruções de onboarding, evidências de QA, resultados de avaliação e autorização de release.

A generalização estará comprovada apenas após estes gates. A POC atual é evidência de viabilidade de parametrização e apresentação, não evidência de execução integral.

## 13. Referências de baseline e evidências

- Repositório: https://github.com/rickwalking/alter-ego/tree/c5e42c2721bd85a06b2be97908a5dee81f7b8a1a
- Processo de entrega: https://github.com/rickwalking/alter-ego/blob/c5e42c2721bd85a06b2be97908a5dee81f7b8a1a/docs/plans/agentic-delivery-system.md
- ADR-008: https://github.com/rickwalking/alter-ego/blob/c5e42c2721bd85a06b2be97908a5dee81f7b8a1a/docs/decisions/0008-agentic-delivery-workflow.md
- Prompt registry: https://github.com/rickwalking/alter-ego/blob/c5e42c2721bd85a06b2be97908a5dee81f7b8a1a/backend/src/rag_backend/agents/prompts/registry.py
- Contrato visual: https://github.com/rickwalking/alter-ego/blob/c5e42c2721bd85a06b2be97908a5dee81f7b8a1a/backend/src/rag_backend/agents/skills/carousel-pipeline/contracts/hero_lower_third_v4.yaml
- Scout v3: https://github.com/rickwalking/alter-ego/blob/c5e42c2721bd85a06b2be97908a5dee81f7b8a1a/ops/grokbot/grok-bot/v3/routine.md
- CI backend baseline: https://github.com/rickwalking/alter-ego/actions/runs/49561062608
- CI frontend commit anterior: https://github.com/rickwalking/alter-ego/actions/runs/48432184439
- Evidências locais desta conversa: `alter_ego_prompt_audit.py`, `alter_ego_prompt_audit_resultados.txt`, `alterego_poc_seguros.zip`, `alterego_demo/README.md`, `alterego_demo/validacao.txt`.
