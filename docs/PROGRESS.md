# Desafio DevOps da Lacrei Saúde

Entrega até **18/12/2026 às 23h59, horário de Brasília**. Reservar o dia 18 para revisão e envio. Este documento resume os critérios do enunciado.

## Retomada

Em 15/12, repositório Git local iniciado na branch main. Git 2.55.0 disponível. O comando python --version falhou no atalho WindowsApps. O Python interno do Codex é 3.12.14. Python 3.13 ainda não confirmado. Docker CLI encontrado, mas docker version não conseguiu acessar dockerDesktopLinuxEngine. Nenhum build confirmado.

Próxima ação — verificar Python 3.13 e o mecanismo Linux do Docker Desktop. Criar ambiente virtual e implementar a API com testes. O Docker pode ser verificado em paralelo ao desenvolvimento da API.

## Critérios de entrega

### 15/12 · Aplicação

- [x] Iniciar Git local e registrar instruções de continuidade.
- [ ] Configurar Python 3.13, Django 5 e dependências via pip.
- [ ] Implementar GET /health e testar código 200, JSON esperado e ausência de informações sensíveis.
- [ ] Criar .env.example com placeholders e validar exclusão do .env do Git.

### 16/12 · Container e automação

- [ ] Criar Dockerfile enxuto, com usuário não-root, e .dockerignore. Validar build, usuário, resposta HTTP e logs em stdout/stderr.
- [ ] Configurar GitHub Actions com permissões mínimas, lint Ruff, testes e build Docker. Verificar os resultados e logs sem expor segredos.

### 17/12 · README.md

- [ ] Explicar execução local e Docker, configuração, testes, logs e fluxo de CI/CD com diagrama.
- [ ] Descrever deploy proposto, HTTPS/TLS, CORS, menor privilégio no IAM e gestão de segredos via AWS Secrets Manager ou GitHub Secrets.
- [ ] Detalhar rollback para imagem anterior identificada por digest, critérios de acionamento, verificação e resposta se a recuperação falhar.
- [ ] Incluir checklist de segurança, decisões técnicas, erros encontrados e melhorias futuras.
- [ ] Incluir “Uso de IA e Refatoração” com tarefas assistidas, limitações observadas, mudanças e verificações reais.

### 18/12 · Revisão e envio

- [ ] Validar instruções em cópia limpa e revisar histórico, arquivos e logs para evitar exposição de dados.
- [ ] Confirmar acesso público ao repositório GitHub com README completo e execução bem-sucedida do pipeline no commit entregue.
- [ ] Enviar para desenvolvimento.humano@lacreisaude.com.br com assunto sugerido “[Desafio Técnico - DevOps] - Seu Nome”, link público, motivação pessoal e papel de DevOps na missão. Link de ambiente somente se houver deploy.

## Registro de IA e decisões

15/12 — ChatGPT/Codex organizou os critérios, iniciou o Git e verificou ferramentas locais. Nenhuma correção de código ou execução do pipeline registrada até aqui.
