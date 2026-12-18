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

Os quatro testes verificam o JSON de `/health`, a ausência de autorização CORS para uma origem externa, o erro 404 para uma rota inexistente e o erro 405 para POST, PUT, PATCH e DELETE em `/health`. O comando de teste gera sua própria chave temporária.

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
| Publicação da imagem | Autenticação temporária no ECR e envio de camadas e imagens limitado ao repositório da API. |
| Responsável pelo deploy | Atualizar os serviços Blue e Green do ambiente, registrar revisões da tarefa e limitar `iam:PassRole` aos papéis previstos para ECS. Alterar somente a regra de tráfego da API no ALB. Sem leitura do valor dos segredos. |
| CI de pull requests | Sem credenciais AWS e sem permissão de implantação. |

Referências da AWS — [HTTPS no ALB](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/create-https-listener.html), [sondagens de saúde](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html), [injeção de segredos](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) e [papel de execução](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html).

## Deploy proposto na AWS

A CI termina no teste do container. O procedimento abaixo descreve uma entrega manual após aprovação, sem infraestrutura provisionada. A proposta usa dois serviços ECS Fargate independentes e uma regra do balanceador com dois grupos de destino. Blue identifica a versão estável neste exemplo. Green recebe a candidata.

```mermaid
flowchart TD
    A[Commit aprovado na main] --> B[Publicar imagem no ECR]
    B --> C[Iniciar Green pelo digest]
    C --> D{Saúde e HTTPS aprovados?}
    D -->|Não| E[Manter Blue]
    D -->|Sim| F[Direcionar tráfego para Green]
    F --> G{Serviço estável?}
    G -->|Sim| H[Promover Green]
    G -->|Não| I[Restaurar tráfego para Blue]
```

1. **Registrar a versão estável.** Conferir a execução da CI na `main` e registrar o commit, a revisão da tarefa ativa, o digest da imagem, a configuração do proxy e os pesos da regra do ALB. Preservar a imagem anterior no ECR. Os registros devem conter referências aos segredos, nunca os valores.
2. **Preparar a candidata.** Em uma máquina de publicação autorizada, obter o commit aprovado e construir a imagem. Repetir os testes e o teste HTTP sobre essa imagem antes de publicá-la no Amazon ECR privado com a etiqueta do commit. A CI atual descarta sua imagem, portanto uma reconstrução requer nova validação. Consultar o digest no ECR e usar a referência `<repositorio>@sha256:<digest>` na revisão da tarefa. Fixar também a imagem do proxy e validar o certificado interno.
3. **Subir o ambiente Green.** Atualizar o serviço inativo com a nova revisão. Manter os pesos de produção em Blue 100 e Green 0, sem afinidade de sessão. Conferir as tarefas em execução, os destinos saudáveis e os logs. Uma regra de teste HTTPS previamente restrita à rede da equipe deve encaminhar apenas para Green. Exigir certificado válido, HTTP 200 e JSON exato em `/health`. Conferir também a resposta 404 de uma rota inexistente.
4. **Transferir o tráfego.** Após aprovação, editar a ação de encaminhamento da regra de produção do ALB para Blue 0 e Green 100. Verificar qual grupo recebe as requisições pelas métricas do ALB. O corpo de `/health` é igual nas duas versões. Observar erros 5xx, latência, destinos saudáveis e reinícios por 15 minutos. Manter Blue disponível durante essa janela.
5. **Concluir.** Se o serviço estiver estável, registrar a revisão e o digest aprovados, retirar a regra temporária de teste e reduzir as tarefas do grupo anterior. Manter a revisão e as imagens necessárias para recuperação. Na primeira implantação, sem versão estável anterior, só abrir o acesso público após concluir a validação privada.

## Rollback manual

O objetivo é recuperar a última versão saudável sem reconstruir imagens. Os limites abaixo são critérios propostos para esta demonstração.

| Situação | Ação |
|---|---|
| Falha antes da troca | Cancelar a promoção e manter Blue em 100%. Investigar Green pelos eventos do ECS e logs do container. |
| Após a troca, nenhum destino saudável, três falhas consecutivas de saúde em intervalos de 10 s ou regressão confirmada | Suspender novas entregas. Confirmar a saúde de Blue e restaurar os pesos Blue 100 e Green 0 na regra de produção. O balanceador não transfere automaticamente o peso de um grupo sem destinos saudáveis. |
| Blue já foi reduzido | Restaurar a quantidade de tarefas usando a revisão estável e conferir o digest em execução. Aguardar destinos saudáveis antes de devolver o tráfego. |
| Nenhuma versão saudável | Evitar alternâncias repetidas. Acionar o responsável pelo incidente, restringir o tráfego, investigar certificados, segredos e rede e recuperar a última revisão comprovadamente funcional. |

Após a reversão, confirmar o grupo ativo no ALB e a revisão no ECS. Repetir a consulta HTTPS externa três vezes, exigir HTTP 200 e o JSON esperado e observar a normalização dos erros e da latência. Registrar horários, versões, motivo e resultado antes de reabrir entregas. Esta API não usa banco de dados. Se futuramente houver migrações, validar compatibilidade com a versão anterior antes de reverter.

**Ensaio local.** As imagens 1.0 e 1.1 responderam em portas distintas. Alternar o endereço do cliente testou a disponibilidade de ambas. A troca da regra do ALB e a reversão na AWS permanecem propostas.

Referências — [publicação no ECR](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-push.html), [definição de tarefa Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html) e [encaminhamento ponderado no ALB](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/rule-action-types.html).

## Diagnóstico e decisões

Na [primeira execução da CI](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49679719303), o curl recebeu uma conexão interrompida (erro 56) logo após iniciar o container. A hipótese foi uma consulta prematura. O pipeline passou a aguardar o estado `healthy` por até cerca de 60 segundos antes de verificar a porta publicada. Na [execução seguinte](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49680683221), o estado mudou de `starting` para `healthy` na quarta consulta e a API respondeu HTTP 200.

Na imagem 1.0, a rota de saúde respondia apesar de um erro de permissão em `/.gunicorn`. O canal administrativo do Gunicorn tentava criar um diretório na raiz. Como o serviço dispensa esse canal, a versão 1.1 o desativou com `--no-control-socket`. A nova execução manteve UID 1000, respondeu HTTP 200 e iniciou sem o erro nos logs observados.

### Validação em cópia limpa

Em 16/12/2026, a partir de um novo clone da `main` (`371a31d`), o build no Docker Desktop terminou em 10,2 s. O container ficou `healthy`, executou com UID/GID 1000 e respondeu ao PowerShell com HTTP 200 e `{"status": "ok"}`. Os quatro testes Django passaram na imagem construída e o Ruff 0.14.10 aprovou o código em um container separado.

Os logs registraram um `WORKER TIMEOUT` às 12:35:21 UTC. O worker aguardava dados da conexão e ainda não havia lido a URI. No segundo seguinte, o Gunicorn iniciou outro worker e as consultas voltaram a receber HTTP 200. A mensagem sobre possível falta de memória não confirma a causa. O indicador `OOMKilled` do container era `false` e a medição de memória ocorreu depois do incidente.

Cinco consultas posteriores ao `/health`, lançadas por tarefas do PowerShell, retornaram HTTP 200 entre 2,550 e 4,040 ms. Esse ensaio não reproduziu a espera pela leitura da URI.

### Escolha da configuração do Gunicorn

Em 17/12/2026, comparamos três configurações na mesma imagem, em um container sem rede externa e com o healthcheck automático desativado durante a medição. Para cada configuração, medimos cinco consultas locais a `/health`. Depois, abrimos uma conexão sem enviar dados por dois segundos e consultamos a rota por outra conexão 200 ms após a abertura da primeira. Todas as consultas retornaram HTTP 200 e o JSON esperado.

| Worker | Processos × threads | Mediana normal | Com conexão ociosa | Memória PSS |
|---|---|---:|---:|---:|
| sync | 1 × 1 | 0,53 ms | 1.801,11 ms | 56,8 MiB |
| gthread | 1 × 2 | 0,80 ms | 1,38 ms | 56,8 MiB |
| gthread | 2 × 2 | 0,75 ms | 1,44 ms | 88,6 MiB |

Escolhemos `gthread` com um worker e duas threads. Nesse ensaio, a API respondeu enquanto a outra conexão permanecia aberta e manteve a mesma memória proporcional (PSS) observada com `sync`. O segundo worker consumiu 31,8 MiB adicionais. A amostra de uma consulta por configuração com conexão ociosa demonstra o atraso nesse cenário específico. A causa do timeout original segue desconhecida.

Na validação local da imagem 1.2, o Gunicorn 27.0.1 iniciou com `gthread`, o container ficou `healthy` e `GET /health` retornou HTTP 200 com o JSON esperado pela porta publicada no Windows. Os quatro testes Django passaram.

## Melhorias futuras

- Repetir as medições sob carga representativa e avaliar o impacto do reinício do único worker na disponibilidade.
- Fixar a imagem base por digest e travar as dependências do servidor para tornar builds reproduzíveis.
- Publicar a própria imagem aprovada na CI e promover o mesmo digest após revisão, com credenciais temporárias e aprovação por ambiente.
- Criar alertas de destinos indisponíveis e erros 5xx e ensaiar o rollback em homologação.

## Uso de IA e Refatoração

O Codex preparou o ensaio local com uma conexão ociosa. A comparação orientou a escolha de um worker com duas threads em vez dos dois workers sugeridos inicialmente. O teste mediu o efeito de uma conexão em espera, sem reproduzir o timeout original.

ChatGPT e Codex auxiliaram na API, nos testes, no Dockerfile, no workflow e na documentação. A configuração inicial deixou o Gunicorn tentar escrever na raiz e consultou o container antes de confirmar sua disponibilidade. Após revisar os logs, desativamos o canal administrativo e adicionamos a espera pelo healthcheck. Validamos as mudanças no Docker local e no [GitHub Actions](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49788358259). A execução nativa no Windows e a arquitetura AWS não foram validadas nesse ambiente.
