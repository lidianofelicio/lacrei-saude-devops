# Desafio DevOps da Lacrei Saúde

Entrega até **18/12/2026 às 23h59, horário de Brasília**. Reservar o dia 18 para revisão e envio. Este documento resume os critérios do enunciado.

## Retomada

Em 15/12, o PowerShell confirmou Python 3.13.16 na imagem base. A primeira tentativa de build omitiu o contexto. Com `docker build -t lacrei-saude-api:1.0 .`, o Docker concluiu 12/12 etapas em 13,5 s, incluindo pip check. Imagem local criada.

O PowerShell confirmou Django 5.2.20, asgiref 3.14.0 e sqlparse 0.6.1. Com as versões fixadas e UID/GID 1000, os três testes passaram em 0,005 s (200 e JSON exato, 404, 405). Nenhum banco foi necessário.

O Docker reportou `healthy` para lacrei-saude-devops. A consulta pelo Windows a `http://127.0.0.1:8000/health` retornou HTTP 200 e `{"status": "ok"}` via Gunicorn. O comando `id` confirmou UID/GID 1000 e `docker logs` exibiu registros de acesso e inicialização.

A imagem 1.0 registrou erro de permissão em `/.gunicorn` ao iniciar o canal de administração. O Dockerfile passou a usar `--no-control-socket` (Gunicorn >= 25.1.0), pois o serviço dispensa esse canal. O build da imagem 1.1 concluiu 12/12 etapas em 9,9 s. Gunicorn 27.0.1 iniciou sem o erro nos logs observados, com UID/GID 1000 e estado healthy.

O cliente PowerShell alternou entre as portas 8000, 8001, 8000 e 8001. As quatro consultas a /health retornaram HTTP 200 e `{"status":"ok"}`. Ensaio local sem alteração de roteamento ou deploy.

No Docker local, o Ruff 0.14.10 retornou `All checks passed!` com Python 3.13 e as regras de `ruff.toml`. O PR #1 foi integrado à main sem execução de CI.

Na [primeira execução do PR #2](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49679719303), a consulta HTTP falhou com curl 56. Após aguardar o healthcheck, os três jobs passaram no PR e na [main após o merge](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49785331332) em 16/12.

Em 16/12, na branch feat/security, o Ruff passou e os quatro testes Django foram aprovados no Docker local em 0,006 s de testes. A nova verificação confirmou HTTP 200 sem autorização CORS para a origem externa simulada. Documentados os controles locais e a proposta de TLS, IAM e Secrets Manager. O PR #3 foi integrado no commit `ea30ed2`. A [CI na main](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49788358259) passou nos três jobs, incluindo quatro testes Django. Próxima ação — revisar a documentação de deploy e rollback e validar a entrega em cópia limpa.

Em 16/12, o PR #4 integrou a documentação de deploy e rollback na main (`371a31d`). A [CI #7](https://github.com/lidianofelicio/lacrei-saude-devops/actions/runs/49790898516) passou no Ruff, nos quatro testes e no build com HTTP 200. Um clone da main sem credenciais fornecidas trouxe 17 arquivos e passou em `git fsck`. A revisão do histórico da main e dos logs dessa execução não encontrou credenciais nos padrões pesquisados.

Em 16/12, a [validação em cópia limpa](../README.md#validação-em-cópia-limpa) no PowerShell com Docker Desktop confirmou o build, UID/GID 1000, HTTP 200, quatro testes em 0,005 s e Ruff com `All checks passed!`. Houve um timeout com recuperação automática do worker. A causa continua em aberto. Próxima ação — conferir a CI após integrar a revisão documental e preparar o envio.

Em 17/12, o [ensaio com conexão ociosa](../README.md#escolha-da-configuração-do-gunicorn) mediu 1.801,11 ms com sync e 1,38 ms com gthread em um processo com duas threads. O Dockerfile passou a usar essa segunda configuração.

Na imagem local `lacrei-saude-api:1.2`, o comando de inicialização especificou um worker e duas threads. Os logs confirmaram o uso de `gthread` no Gunicorn 27.0.1. O Docker reportou `healthy` e o PowerShell recebeu HTTP 200 com `{"status": "ok"}` em `127.0.0.1:8082/health`. Os quatro testes Django passaram em 0,005 s. Próxima ação — conferir a CI do PR e da main após a integração.

## Critérios de entrega

### 15/12 · Aplicação

- [x] Iniciar Git local e registrar instruções de continuidade.
- [x] Validar Python 3.13 no Docker.
- [x] Validar Django 5 e dependências via pip.
- [x] Implementar GET /health e testar código 200, JSON esperado e ausência de informações sensíveis.
- [x] Criar .env.example com placeholders e validar exclusão do .env do Git.

### 16/12 · Container e automação

- [x] Criar Dockerfile e .dockerignore e validar o build local.
- [x] Conferir healthcheck e resposta HTTP pelo Windows.
- [x] Conferir usuário não-root e logs em stdout/stderr no container em execução.
- [x] Validar a correção do erro de inicialização do canal de administração na imagem 1.1.
- [x] Executar o lint com Ruff no Docker local.
- [x] Configurar GitHub Actions com permissões mínimas, lint Ruff, testes e build Docker. Verificar os resultados e logs sem expor segredos.

### 17/12 · README.md

- [x] Explicar execução local e Docker, configuração, testes, logs e fluxo de CI/CD com diagrama.
- [x] Descrever deploy proposto, HTTPS/TLS, CORS, menor privilégio no IAM e gestão de segredos via AWS Secrets Manager ou GitHub Secrets.
- [x] Detalhar rollback para imagem anterior identificada por digest, critérios de acionamento, verificação e resposta se a recuperação falhar.
- [x] Incluir checklist de segurança, decisões técnicas, erros encontrados e melhorias futuras.
- [x] Incluir “Uso de IA e Refatoração” com tarefas assistidas, limitações observadas, mudanças e verificações reais.

### 18/12 · Revisão e envio

- [x] Validar as instruções com Docker em cópia limpa e revisar histórico, arquivos e logs para evitar exposição de dados.
- [x] Confirmar acesso público ao repositório com README e CI aprovada na main em `371a31d`.
- [ ] Conferir a execução do pipeline na main após a integração da mudança do Gunicorn.
- [ ] Enviar para desenvolvimento.humano@lacreisaude.com.br com assunto sugerido “[Desafio Técnico - DevOps] - Seu Nome”, link público, motivação pessoal e papel de DevOps na missão. Link de ambiente somente se houver deploy.

## Registro de IA e decisões

15/12 — ChatGPT/Codex organizou os critérios, iniciou o Git, preparou a API e escreveu os testes. O PowerShell rejeitou a sequência com && na primeira tentativa. O comando com aspas simples e o nome requirements.txt corrigido funcionou. O alerta do pip sobre root desapareceu ao usar um usuário sem privilégios e um ambiente virtual temporário.
