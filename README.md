# Lacrei Saúde — Desafio DevOps

API de demonstração em Django 5.2 e Python 3.13. A rota `GET /health` retorna HTTP 200 com `{"status": "ok"}`. Ela verifica se o servidor consegue responder a uma consulta HTTP. O serviço não usa banco de dados nem processa dados de pacientes.

## Execução com Docker

Com o Docker Desktop em modo Linux, abra o PowerShell na raiz do repositório. Os comandos abaixo criam uma chave temporária para desenvolvimento e limitam o acesso ao computador local.

```powershell
docker build -t lacrei-saude-api:local .
$env:DJANGO_SECRET_KEY = docker run --rm lacrei-saude-api:local python -c "import secrets; print(secrets.token_urlsafe(64))"
docker run -d --name lacrei-local -p 127.0.0.1:8080:8000 -e DJANGO_SECRET_KEY lacrei-saude-api:local
Remove-Item Env:DJANGO_SECRET_KEY
```

Depois que o Gunicorn iniciar, confira a resposta, o usuário e os logs.

```powershell
curl.exe -i http://127.0.0.1:8080/health
docker exec lacrei-local id
docker logs --tail 15 lacrei-local
docker ps --filter "name=lacrei-local"
```

O processo usa UID e GID 1000. O Docker consulta a rota de saúde periodicamente. Para encerrar e remover apenas esse container de demonstração, execute `docker stop lacrei-local` e depois `docker rm lacrei-local`.

## Lint com Ruff

Na raiz do projeto, execute no PowerShell com Docker Desktop em modo Linux.

```powershell
docker run --rm --user 1000:1000 -e HOME=/tmp -v "${PWD}:/app:ro" -w /app python:3.13-slim sh -c 'python -m venv /tmp/venv && /tmp/venv/bin/pip install -r requirements-dev.txt && /tmp/venv/bin/ruff check --no-cache .'
```

O Ruff verifica o código com as regras de `ruff.toml`. O diretório do projeto é montado somente para leitura. A versão do Ruff está fixada em `requirements-dev.txt` e fica fora da imagem da API.

## Testes

```powershell
docker run --rm lacrei-saude-api:local python manage.py test -v 2
```

Os testes verificam o conteúdo exato da resposta, o erro 404 para uma rota inexistente e o erro 405 para POST, PUT, PATCH e DELETE em `/health`. O comando de teste gera sua própria chave temporária.

## Execução local sem Docker

Com Python 3.13 e o inicializador `py` disponíveis no Windows, execute na raiz do projeto.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py test -v 2
$env:DJANGO_SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8080
```

Consulte [a rota de saúde](http://127.0.0.1:8080/health). Use Ctrl+C para encerrar o servidor de desenvolvimento e `Remove-Item Env:DJANGO_SECRET_KEY` para limpar a variável da sessão. O arquivo `.env.example` documenta os nomes das variáveis. O Django lê os valores do ambiente do processo.

## Integração contínua

O [workflow de CI](.github/workflows/ci.yml) é acionado por pull requests destinados à `main` e por pushes na `main`. Cada execução usa máquinas temporárias do GitHub Actions com acesso de leitura ao conteúdo do repositório. Um novo envio para o mesmo PR cancela a execução anterior em andamento.

```mermaid
flowchart TD
    A[PR ou push na main] --> B[Lint com Ruff]
    A --> C[Testes Django]
    B --> D{Ambos passaram?}
    C --> D
    D -->|Sim| E[Build Docker]
    D -->|Não| F[Build ignorado]
    E --> G[Validar UID e GET /health]
```

O build identifica a imagem pelo SHA da execução. O teste inicia o container com uma chave descartável, verifica o usuário sem privilégios de root e exige HTTP 200 com o JSON esperado. A etapa final coleta logs e remove o container. Consulte a aba [Actions](https://github.com/lidianofelicio/lacrei-saude-devops/actions) para ver a saída de cada etapa. O fluxo termina no ambiente de CI, sem publicar imagens ou executar deploy.

## Política de CORS

O monitor de saúde consulta a API diretamente e dispensa acesso por JavaScript de outros sites. Por isso, a resposta de `GET /health` não inclui `Access-Control-Allow-Origin`. O teste de CORS envia uma origem externa fictícia e verifica tanto o HTTP 200 quanto a ausência desse cabeçalho.

O navegador impede a leitura da resposta pelo script de outra origem. Clientes como curl continuam podendo consultar a rota. CORS não substitui autenticação ou autorização. Se houver uma interface web em outro domínio, a proposta é autorizar apenas origens HTTPS explícitas por ambiente e os métodos e cabeçalhos necessários, sem liberar `*`.

## Diagnóstico e decisões

Na [primeira execução da CI](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49679719303), o curl recebeu uma conexão interrompida (erro 56) logo após iniciar o container. A hipótese foi uma consulta prematura. O pipeline passou a aguardar o estado `healthy` por até cerca de 60 segundos antes de verificar a porta publicada. Na [execução seguinte](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49680683221), o estado mudou de `starting` para `healthy` na quarta consulta e a API respondeu HTTP 200.

Na imagem 1.0, a rota de saúde respondia apesar de um erro de permissão em `/.gunicorn`. O canal administrativo do Gunicorn tentava criar um diretório na raiz. Como o serviço dispensa esse canal, a versão 1.1 o desativou com `--no-control-socket`. A nova execução manteve UID 1000, respondeu HTTP 200 e iniciou sem o erro nos logs observados.

## Uso de IA e Refatoração

ChatGPT e Codex auxiliaram na API, testes, configuração Docker e documentação. A primeira configuração gerada não previu a tentativa de escrita do Gunicorn na raiz. A inspeção dos logs revelou a falha e orientou a correção descrita acima. Os testes e as duas imagens foram executados localmente com Docker. A execução nativa no Windows ainda precisa de validação.
