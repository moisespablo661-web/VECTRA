# Dockerfile - VECTRA 2.0 (Ambiente de Testes, Qualidade e CI Reproduzível)
FROM python:3.11-slim

# Evita criação de arquivos .pyc e buffer de saída
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Instala dependências de compilação essenciais
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copia requisitos e instala dependências de aplicação e teste
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir flake8 bandit pip-audit

# Copia o código-fonte, suíte de testes e arquivos de configuração
COPY src/ ./src/
COPY tests/ ./tests/
COPY main.py .
COPY pytest.ini .

# Usuário não-root para execução segura (Princípio do menor privilégio)
RUN useradd -m -u 1000 vectrauser && chown -R vectrauser:vectrauser /app
USER vectrauser

# Executa testes automatizados como comando padrão
CMD ["pytest", "-v"]
