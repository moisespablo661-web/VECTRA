# VECTRA 2.0 — Guia de Arquitetura, DevOps, Segurança e CI/CD

Este documento formaliza a arquitetura, práticas de segurança, pipeline de integração contínua (CI/CD) e contêinerização implementadas no ecossistema do **VECTRA 2.0**.

---

## 1. Visão Geral da Arquitetura

O **VECTRA 2.0** é uma plataforma de loja de itens e jogos virtuais desenvolvida em arquitetura modular monolítica orientada a serviços de domínio:

- **Camada de Apresentação (UI)**: Desenvolvida com `Flet 1.1.2`, adotando componentes de tela desacoplados (`WelcomeScreen`, `LoginScreen`, `RegisterScreen`, `MainAppScreen`).
- **Camada de Serviços (Domínio)**:
  - `AuthService`: Autenticação e gestão de identidade com suporte a hashing criptográfico moderno (`Argon2` e `BCrypt`).
  - `CatalogService`: Consulta, filtros de vitrine e validação de produtos.
  - `WalletService`: Gestão de saldo em GameCoins (GC), débitos e auditoria transacional.
  - `PurchaseService`: Orquestração transacional de compras com suporte a checkout unitário e em lote.
- **Camada de Persistência**: SQLite relacional local (`vectra.db`) configurado com chaves estrangeiras (`PRAGMA foreign_keys = ON`) e restrições de integridade estritas (`CHECK constraints`).

---

## 2. Matriz de Segurança e Proteções Implementadas

O cenário crítico auditado e protegido é a **segurança da carteira virtual (GC)** e a **integridade do sistema de compras**:

| Vetor de Risco | Mitigação Implementada | Validação por Teste |
| :--- | :--- | :--- |
| **Manipulação Indevida de Saldo** | `CHECK (balance_gc >= 0)` a nível de banco e validação estrita de tipos em `WalletService` impedindo valores <= 0, `None` e booleanos (`True`/`False`). | `test_sec_01`, `test_sec_04`, `test_sec_08` |
| **Preço Falsificado pelo Cliente** | O preço é buscado diretamente da vitrine oficial no banco pelo `product_id` dentro da transação atômica. | `test_purchase_success_when_sufficient_balance` |
| **Ataque de Replay / Clique Duplo** | Identificador de transação único (`transaction_id`) e restrição `UNIQUE` na tabela `purchases`. | `test_sec_03`, `test_sec_09` |
| **Inconsistência Financeira (Race Condition)** | Transações abertas com `BEGIN IMMEDIATE` no SQLite, reservando bloqueio de escrita exclusivo. | `test_concurrent_purchases_cannot_overdraw_wallet` |
| **Falha Parcial durante Checkout** | Uso de atomicidade estrita: débito e inserção em histórico ocorrem na mesma transação. Qualquer exceção dispara `ROLLBACK` total. | `test_sec_10_transactional_integrity_and_complete_rollback` |

---

## 3. Ferramentas DevOps e Justificativas de Escolha

1. **Pytest (Suite de Testes Automatizados)**:
   - *Papel*: Execução de testes unitários e de integração com isolamento de banco em memória/temporário via fixture `temp_db`.
   - *Configuração*: `pytest.ini` configurado para ignorar backups e artefatos de edição.
2. **Bandit (SAST - Static Application Security Testing)**:
   - *Papel*: Análise de segurança de código-fonte estático para detecção de vulnerabilidades comuns (SQL injection, hardcoded secrets, chamadas perigosas).
   - *Execução*: `bandit -r src -ll -ii` (analisa apenas severidade e confiança médias/altas).
3. **Flake8 (Linter e Validação Sintática)**:
   - *Papel*: Identificação precoce de erros sintáticos e variáveis indefinidas (`E9,F63,F7,F82`) antes da execução de testes.
4. **pip-audit (SCA - Software Composition Analysis)**:
   - *Papel*: Auditoria de segurança de dependências de terceiros contra bancos de vulnerabilidades conhecidas (CVE/OSV).
   - *Execução*: `pip-audit -r requirements.txt`.
5. **Docker**:
   - *Papel*: Empacotamento leve e reproduzível para execução padronizada dos testes e auditorias em qualquer ambiente (desenvolvedor ou servidor CI).
   - *Segurança*: Container baseado em `python:3.11-slim`, executando sob usuário não-root (`vectrauser`) e com `.dockerignore` protegendo o contexto.
6. **GitHub Actions**:
   - *Papel*: Orquestração automatizada da esteira de CI a cada `push` e `pull_request` nas branches `master` e `main`.

---

## 4. Pipeline de CI/CD (`.github/workflows/ci.yml`)

A esteira executa dois jobs integrados:

```mermaid
flowchart TD
    A[Push / PR para master ou main] --> B[Job: build-and-test]
    B --> C[Checkout do Código]
    C --> D[Setup Python 3.11 & Pip Cache]
    D --> E[Instalação de Dependências]
    E --> F[Verificação Sintática: compileall]
    F --> G[Linter de Sintaxe: flake8]
    G --> H[Auditoria SAST: Bandit]
    H --> I[Auditoria SCA: pip-audit]
    I --> J[Suíte de Testes: Pytest]
    J --> K[Job: docker-check]
    K --> L[Build da Imagem Docker]
    L --> M[Execução dos Testes no Contêiner Isolado]
    M --> N[Aprovação / Bloqueio do Pipeline]
```

*Regra de Ouro*: O pipeline é estritamente bloqueante. A falha em qualquer passo (sintaxe, vulnerabilidade ou teste de segurança) aborta imediatamente a esteira.

---

## 5. Como Executar Localmente

### Ambiente Virtual Python
```bash
# Ativar venv
.\.venv\Scripts\activate

# Executar suíte completa de testes
pytest -v

# Executar especificamente a suíte de segurança
pytest tests/test_security.py -v
```

### Ambiente Contêinerizado (Docker)
```bash
# Construir imagem de testes
docker build -t vectra-app:local .

# Executar os testes dentro do container
docker run --rm vectra-app:local
```
