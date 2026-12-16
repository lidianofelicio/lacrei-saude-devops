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

## Checklist de segurança

Controles aplicados no repositório e na CI

- [x] O Git ignora `.env`. O arquivo `.env.example` contém somente nomes e valores de exemplo. O `.dockerignore` limita a cópia ao código e às dependências necessárias.
- [x] O Django usa `DEBUG = False`, restringe os hosts e exige uma chave na inicialização. Os testes e o pipeline geram chaves temporárias. A CI mascara o valor usado no container.
- [x] A imagem executa o Gunicorn com UID/GID 1000. A CI reprova UID 0, aguarda o estado saudável e confere HTTP 200 e o JSON exato.
- [x] O workflow concede apenas `contents: read`, fixa as Actions por SHA e desativa a persistência das credenciais do checkout.
- [x] A resposta de saúde não libera leitura pela origem externa testada. O log de acesso do Gunicorn registra método, status e duração, sem URL, corpo ou cabeçalhos.

## Segurança proposta para a AWS

Esta arquitetura não foi provisionada. O HTTP mostrado nos exemplos locais fica restrito ao computador de desenvolvimento.

### HTTPS e acesso à rede

O Application Load Balancer (ALB) receberia as conexões públicas na porta 443 com certificado do AWS Certificate Manager para o domínio da API e política TLS 1.2 ou superior. A porta 80 serviria apenas para redirecionar para HTTPS. As tarefas do ECS Fargate ficariam em sub-redes privadas, sem IP público. O grupo de segurança das tarefas aceitaria a porta de serviço apenas do grupo do ALB.

Para manter TLS também no trecho privado, a tarefa incluiria um proxy TLS na porta 8443. O ALB usaria um grupo de destinos HTTPS e o proxy encaminharia para o Gunicorn na mesma tarefa em `127.0.0.1:8000`. A porta 8000 ficaria inacessível pela rede. A imagem atual da API, isoladamente, serve HTTP.

O ALB consultaria `GET /health` por HTTPS. Como a sondagem usa o IP privado do destino no cabeçalho `Host`, o proxy aceitaria esse host apenas para a sondagem e encaminharia essa requisição com `Host: 127.0.0.1`. Para o tráfego normal, validaria e preservaria o domínio público. Em produção, `DJANGO_ALLOWED_HOSTS` incluiria esse domínio e `127.0.0.1`, sem curingas. Antes de liberar tráfego, verificar certificado, redirecionamento, saúde dos destinos e rejeição de hosts desconhecidos.

### Segredos e permissões IAM

Cada ambiente teria sua própria `DJANGO_SECRET_KEY` no AWS Secrets Manager. A definição de tarefa do ECS referenciaria o ARN do segredo em `secrets`. O ECS injetaria o valor ao iniciar o container. Após uma rotação, iniciar novas tarefas, validar a saúde e substituir as antigas. Nunca imprimir o ambiente nos logs.

| Identidade | Acesso previsto |
|---|---|
| Papel de execução do ECS | Ler a imagem no ECR, enviar logs ao grupo dedicado e usar `secretsmanager:GetSecretValue` apenas no ARN do ambiente. Se houver chave KMS gerenciada pelo cliente, limitar `kms:Decrypt` a essa chave. |
| Aplicação | Nenhuma permissão de API AWS. O endpoint de saúde não acessa recursos da conta. |
| Responsável pelo deploy | Atualizar apenas o serviço do ambiente, registrar revisões da tarefa e limitar `iam:PassRole` aos papéis previstos para ECS. Sem leitura do valor dos segredos. |
| CI de pull requests | Sem credenciais AWS e sem permissão de implantação. |

Referências da AWS — [HTTPS no ALB](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/create-https-listener.html), [sondagens de saúde](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html), [injeção de segredos](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) e [papel de execução](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html).

## Diagnóstico e decisões

Na [primeira execução da CI](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49679719303), o curl recebeu uma conexão interrompida (erro 56) logo após iniciar o container. A hipótese foi uma consulta prematura. O pipeline passou a aguardar o estado `healthy` por até cerca de 60 segundos antes de verificar a porta publicada. Na [execução seguinte](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49680683221), o estado mudou de `starting` para `healthy` na quarta consulta e a API respondeu HTTP 200.

Na imagem 1.0, a rota de saúde respondia apesar de um erro de permissão em `/.gunicorn`. O canal administrativo do Gunicorn tentava criar um diretório na raiz. Como o serviço dispensa esse canal, a versão 1.1 o desativou com `--no-control-socket`. A nova execução manteve UID 1000, respondeu HTTP 200 e iniciou sem o erro nos logs observados.

## Uso de IA e Refatoração

ChatGPT e Codex auxiliaram na API, testes, configuração Docker e documentação. A primeira configuração gerada não previu a tentativa de escrita do Gunicorn na raiz. A inspeção dos logs revelou a falha e orientou a correção descrita acima. Os testes e as duas imagens foram executados localmente com Docker. A execução nativa no Windows ainda precisa de validação.
