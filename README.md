# 📊 Índice IGP-M Diário (`buscar_igpm.py`)

Automação em Python que consulta a série oficial do **IGP-M (FGV)** diretamente na API do **Banco Central do Brasil (SGS Série 189)**, calcula o acumulado composto dos últimos 12 meses e gera automaticamente um **relatório visual em PDF** e uma **calculadora interativa em HTML** para reajuste de contratos e aluguéis.

---

## ✨ Funcionalidades

- 🔄 **Consulta Oficial com Retentativas:** Busca os últimos fechamentos da série 189 do BCB com tratamento de falhas e timeout.
- 📐 **Cálculo Contratual Inteligente:** Calcula o fator acumulado real dos últimos 12 meses e aplica automaticamente o **piso de 0,00%** em caso de deflação (mantendo o valor vigente do contrato).
- 📄 **Relatório PDF Completo:** Gera um painel em A4 (`Ultimo IGPM dia DD-MM-AAAA.pdf`) com cards de resumo, gráfico de barras dos últimos 12 meses, tabela rápida de valores reajustados e histórico de fechamentos.
- 🧮 **Calculadora Interativa (HTML):** Cria o arquivo `calculadora_igpm.html` com cálculo instantâneo em reais (`R$`), atalhos de valores e uma aba dedicada para contratos em vigência contínua ou pós-término.
- 🎨 **Template Editável:** Separa a estrutura visual da calculadora em `calculadora_template.html` (gerado automaticamente na primeira execução) para facilitar customizações sem alterar o código Python.
- 🗂️ **Gestão Automática de Arquivos:** Mantém o histórico das últimas 25 execuções em `historico_execucoes.json`, limpa relatórios antigos (mantendo os 10 mais recentes) e evita erros caso o PDF do dia já esteja aberto.

---

## 🛠️ Requisitos

- **Python 3.8+**
- Biblioteca **`fpdf2`** (instalada automaticamente pelo script na primeira execução, caso não esteja presente no ambiente).

---

## 🚀 Como Instalar e Usar

1. Clone o repositório:

```bash
git clone [https://github.com/st4rk1503/indice-igpm-diario.git](https://github.com/st4rk1503/indice-igpm-diario.git)
cd indice-igpm-diario
```

2. Execute o script principal:

```bash
python buscar_igpm.py
```

### ⚙️ Opções de Execução (Flags)

- **Execução padrão (uso manual):** Gera os arquivos e abre automaticamente a pasta de saída, o PDF do dia e a calculadora HTML.

```bash
python buscar_igpm.py
```

- **Atualizar sem abrir janelas (`--sem-abrir`):** Atualiza o PDF, o HTML e o histórico silenciosamente, sem abrir arquivos na tela.

```bash
python buscar_igpm.py --sem-abrir
```

- **Modo agendado (`--auto`):** Ideal para o Agendador de Tarefas do Windows — só abre os arquivos na tela quando detectar um novo fechamento mensal divulgado pelo Banco Central.

```bash
python buscar_igpm.py --auto
```

---

## 📁 Estrutura de Arquivos Gerados

```text
indice-igpm-diario/
├── buscar_igpm.py                 # Script principal
├── calculadora_template.html      # Template HTML/CSS/JS da calculadora (gerado automaticamente)
└── Relatorios_IGPM/               # Pasta de saída criada automaticamente
    ├── Ultimo IGPM dia DD-MM-AAAA.pdf
    ├── calculadora_igpm.html
    └── historico_execucoes.json
```

---

## 👨‍💻 Autor

Desenvolvido por **[st4rk](https://github.com/st4rk1503)** para agilizar consultas e cálculos de reajuste contratual no dia a dia.
