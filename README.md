# Megera – Alexa Skill com AWS Lambda (Python 3.12) + OpenAI

"Alexa, Megera! &lt;prompt&gt;"

Megera é uma Alexa Skill que captura um prompt de voz do usuário e o encaminha para o modelo ChatGPT (ex: `gpt-5-chat`) da OpenAI, respondendo em linguagem natural. A função backend roda em AWS Lambda (Python 3.12) e será integrada ao Alexa Skills Kit. Em desenvolvimento a chave OpenAI é lida de um arquivo `.env`; em produção deverá ser migrada para um serviço seguro (AWS Secrets Manager ou SSM Parameter Store).

---

## ✨ Objetivos

- Ativação por frase: `Alexa, Megera! &lt;prompt&gt;`
- Captura livre de texto via slot de busca (`AMAZON.SearchQuery`)
- Chamada a OpenAI (Chat Completion / Responses API) com controle de tokens
- Resposta falada e (opcional) cartão de texto no app Alexa
- Observabilidade (logs estruturados) e tratamento de erros resiliente

---

## 🧱 Arquitetura (Visão Lógica)

```text
[Usuário]
   │  "Alexa, Megera! explique buracos negros"
   ▼
[Dispositivo Alexa]
   ▼  (JSON IntentRequest - PromptIntent com slot userPrompt)
[Alexa Skill Service]
   ▼  (Invoke Lambda - payload)
[AWS Lambda (Python 3.12)]
   │  1. Extrai slot
   │  2. Valida / sanitiza
   │  3. Chama OpenAI (chat)
   │  4. Aplica pós-processamento (truncar / ajustar SSML)
   ▼
[Resposta JSON]
   ▼
[Alexa Voice + Card]
```

---

## 📁 Estrutura Sugerida do Projeto

```text
/ (raiz)
  README.md
  template.yaml            # (se usar AWS SAM)
  requirements.txt
  src/
    handler.py             # Função Lambda principal
    openai_client.py       # Wrapper de chamada ao modelo
    intent_router.py       # Roteamento de intents
    speech_utils.py        # Geração de fala / SSML
  tests/
    test_handler.py
  .env                     # Somente local (NÃO commitar)
```

(Atualmente existe `index.mjs` – pode ser removido ao migrar tudo para Python.)

---

## 🔐 Variáveis de Ambiente

Coloque no `.env` (apenas local):

```env
OPENAI_API_KEY=sk-...                # Chave OpenAI
OPENAI_MODEL=gpt-5-chat              # Nome do modelo (ajuste conforme disponível)
OPENAI_API_BASE=https://api.openai.com/v1  # (opcional se default)
MAX_TOKENS=400
LOG_LEVEL=INFO
TIMEOUT_SECONDS=12
```

Produção: usar AWS Secrets Manager ou SSM Parameter Store e injetar via Lambda Environment Variables (ou fetch dinâmico em cold start).

---

## 🧪 Exemplo de Handler (Simplificado)

```python
# src/handler.py
import os, json
from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.utils import is_intent_name
from openai_client import ask_model

MODEL = os.getenv("OPENAI_MODEL", "gpt-5-chat")

class PromptIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("PromptIntent")(handler_input)

    def handle(self, handler_input):
        slots = handler_input.request_envelope.request.intent.slots
        user_prompt = slots.get("userPrompt").value if slots else None
        if not user_prompt:
            speech = "Não entendi o que você quer saber. Repita, por favor."
            return handler_input.response_builder.speak(speech).ask(speech).response
        answer = ask_model(user_prompt, model=MODEL)
        speech = answer[:7900]  # limite de segurança antes de SSML
        return handler_input.response_builder.speak(speech).response

sb = SkillBuilder()
sb.add_request_handler(PromptIntentHandler())

lambda_handler = sb.lambda_handler()
```

```python
# src/openai_client.py
import os, openai
openai.api_key = os.getenv("OPENAI_API_KEY")

def ask_model(prompt: str, model: str):
    completion = openai.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=int(os.getenv("MAX_TOKENS", "400")),
        temperature=0.7,
    )
    return completion.choices[0].message.content.strip()
```

(A API exata pode mudar — ajuste à versão real do SDK OpenAI no momento da implementação.)

---

## 🗣️ Modelo de Interação (Alexa)

- Tipo de Skill: Custom
- Locale inicial: pt-BR (pode adicionar en-US, etc.)
- Intents:
  - PromptIntent
    - Slot: `userPrompt` (tipo `AMAZON.SearchQuery`) — captura frase livre após wake phrase
  - AMAZON.HelpIntent
  - AMAZON.CancelIntent / AMAZON.StopIntent
  - AMAZON.FallbackIntent
- Frase de exemplo principal:
  - "Megera explique buracos negros"
  - "Megera faça um poema sobre o mar"
  - "Megera quais são as capitais do nordeste"

Importante: A frase de ativação (Invocation Name) no console Alexa deve permitir transição natural para a continuação do enunciado. Verifique diretrizes de branding (nome não pode conflitar com marcas registradas ou termos proibidos).

---

## 🧑‍💻 Desenvolvimento Local

### 1. Clonar e instalar

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # criar seu .env real
```

### 2. Teste unitário rápido

```bash
pytest -q
```

### 3. Execução local (SAM opcional)

Se usar AWS SAM:

```bash
sam build
sam local invoke MegeraFunction --event events/intent.json
```

Onde `events/intent.json` contém um payload `IntentRequest` simulado.

---

## 🚀 Deploy

### Com AWS Toolkit (VS Code)

1. Clique com botão direito no handler (arquivo Python) > "Deploy to AWS Lambda".
2. Configure runtime Python 3.12, memória (ex: 512MB) e timeout (15s).
3. Adicione Environment Variables (sem chave secreta se for usar Secrets Manager).

### Com SAM CLI

1. Ajuste `template.yaml` com recurso `AWS::Serverless::Function`.
2. `sam build` e `sam deploy --guided`.

### Vinculando à Alexa Skill

1. Criar Skill no Alexa Developer Console.
2. Em Endpoint defina: AWS Lambda Arn (região compatível, ex: `us-east-1`).
3. Salvar e reconstruir modelo de interação.
4. Testar no console (modo Desenvolvimento).

---

## 🔍 Logging & Observabilidade

- Use `aws-lambda-powertools` (Logger, Tracer, Metrics) para logs estruturados JSON.
- Inclua `prompt_length`, `model`, `latency_ms`, `truncated` (bool) nos logs.
- Para tracing, habilitar X-Ray se necessário.

---

## 🛡️ Segurança

- Nunca commitar `.env` (colocar em `.gitignore`).
- Migrar OPENAI_API_KEY para Secrets Manager com rotação automática.
- Validar tamanho do prompt (ex: limitar a 800 caracteres) antes de enviar ao modelo.
- Sanitizar saída (remover SSML proibido / linguagem ofensiva ou usar content filter se disponível).

---

## 💰 Custos & Limites

- Definir `max_tokens` conservador (ex: 400) para reduzir custo.
- Implementar caching (ex: respostas repetidas) se fizer sentido.
- Monitorar métricas de invocações e tempo para ajustar memória (menor duração = menor custo Lambda).

---

## ❗ Tratamento de Erros

| Cenário | Ação |
|---------|------|
| Timeout OpenAI | Responder fallback "Estou com dificuldade agora, tente de novo." |
| 401/403 API | Log crítico, não revelar detalhes ao usuário |
| Conteúdo muito longo | Truncar e adicionar sufixo "..." |
| Slot vazio | Reprompt pedindo reformulação |

Implementar circuit breaker simples (contador de falhas em memória do container) para evitar sobrecarregar API externa.

---

## ✅ Testes

- Unitários: mock de cliente OpenAI.
- Integração: evento JSON de IntentRequest real.
- Contrato: snapshot da resposta Alexa (JSON) com Jest / Pytest + approvals.
- Smoke pós-deploy: `ask simulate -t "Megera explique a fotossíntese" -l pt-BR`.

---

## 🧾 requirements.txt (Exemplo)

```text
openai>=1.0.0
ask-sdk-core>=1.19.0
ask-sdk-model>=1.19.0
aws-lambda-powertools==2.*
python-dotenv>=1.0.0
```

(Ajuste versões conforme lançamento do SDK compatível com o modelo alvo.)

---

## 🔄 Futuras Melhorias

- Cache semântico (faiss / redis) para respostas frequentes
- Suporte multimodal (quando Alexa + modelo permitirem)
- Modo resumo: "Megera resuma ..." aplica prompt engineering pré-definido
- Parametrização dinâmica de temperatura via slot secundário
- Tradução automática se o usuário misturar idiomas

---

## 📌 Checklist de Implementação (Guia Rápido)

- [ ] Definir invocation name e publicar skill
- [ ] Criar PromptIntent + slot SearchQuery
- [ ] Implementar handler Python 3.12
- [ ] Camada de chamada OpenAI isolada
- [ ] Logs estruturados + métricas
- [ ] Segurança (segredo em Secrets Manager)
- [ ] Testes unitários e integração
- [ ] Deploy + vincular ARN
- [ ] Validar na certificação Alexa

---

## 📄 Licença

Definir (ex: MIT, proprietária). Adicionar arquivo `LICENSE` correspondente.

---

## 🙋 Suporte / Contato

Abra issues ou registre tarefas internas conforme o fluxo do time.

---

> Nota: Ajuste nomes de endpoints / SDK conforme a versão real da API OpenAI disponível ("chatgpt5" mencionado no escopo assume um modelo de próxima geração; utilize o identificador oficial quando publicado).
