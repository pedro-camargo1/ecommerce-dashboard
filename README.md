# 🚀 Dashboard Inteligente de E-commerce (Data Analytics)

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red?logo=streamlit)
![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## 🧠 Sobre o Projeto

Este projeto é um **dashboard interativo de análise de dados de e-commerce**, desenvolvido para transformar planilhas comuns em **insights estratégicos automáticos**.

Basta fazer upload de um arquivo **CSV ou Excel**, e o sistema:

✔ Detecta automaticamente as colunas
✔ Trata os dados
✔ Gera visualizações interativas
✔ Entrega insights acionáveis

💡 Ideal para empresas que querem analisar dados **sem precisar de BI complexo ou equipe técnica**

---

## 🎯 Principais Funcionalidades

### 📥 Upload Inteligente de Dados

* Suporte a arquivos `.csv` e `.xlsx`
* Detecção automática de:

  * Data
  * Receita
  * Lucro
  * Status
  * Categoria
  * Canal
  * Estado
  * Cliente e Pedido

---

### 📊 Dashboard Interativo

* KPIs principais (Receita, Lucro, Pedidos)
* Gráfico de evolução temporal 📈
* Distribuição por status (pizza) 🍕
* Análise por categoria e canal 📊
* Mapa geográfico por estado 🗺️
* Dispersão (Receita x Lucro)

---

### 📉 Análise Avançada

* Comparação entre períodos
* Segmentação de clientes (RFM)
* Ranking de categorias e canais
* Previsão de receita

---

### 🧪 Qualidade de Dados

* Detecção de dados faltantes
* Identificação de inconsistências
* Validação automática de colunas

---

### 📤 Exportação de Relatórios

* Download dos dados filtrados (CSV)
* Exportação de relatório em PDF

---

## 🛠️ Tecnologias Utilizadas

* **Python**
* **Pandas**
* **Streamlit**
* **Plotly**
* **OpenPyXL**

---

## ▶️ Como Executar o Projeto

### 1️⃣ Clone o repositório

```bash
git clone https://github.com/pedro-camargo1/ecommerce-dashboard.git
cd ecommerce-dashboard
```

### 2️⃣ Instale as dependências

```bash
pip install -r requirements.txt
```

### 3️⃣ Execute o projeto

```bash
python -m streamlit run app.py
```

---

## 📁 Estrutura do Projeto

```
📦 ecommerce-dashboard
 ┣ 📂 data
 ┣ 📂 utils
 ┣ 📜 app.py
 ┣ 📜 requirements.txt
 ┗ 📜 README.md
```

---

## 📌 Modelo de Dados Aceito

O sistema funciona melhor com planilhas contendo:

| Coluna      | Descrição                |
| ----------- | ------------------------ |
| data_pedido | Data da venda            |
| valor_total | Receita                  |
| lucro       | Lucro                    |
| status      | Situação do pedido       |
| categoria   | Categoria do produto     |
| canal       | Canal de venda           |
| estado      | Localização              |
| cliente_id  | Identificador do cliente |
| pedido_id   | Identificador do pedido  |

---

## 🧠 Diferencial do Projeto

Este projeto não é apenas um dashboard.

Ele foi pensado como um **produto de dados**, com foco em:

* Automação total (zero configuração manual)
* Experiência do usuário
* Aplicação real no mercado
* Escalabilidade para empresas

---

## 📸 Preview

<img width="1912" height="897" alt="image" src="https://github.com/user-attachments/assets/019ffff6-6326-4ac3-a47d-aae7065ea351" />
<img width="1911" height="898" alt="image" src="https://github.com/user-attachments/assets/36dc8294-2f31-4fc6-b0e6-864dacd64e1e" />



---

## 👨‍💻 Autor

**Pedro Camargo**
📍 Brasília - DF

* 💼 Em busca de oportunidades em Dados / TI
* 🔗 GitHub: https://github.com/pedro-camargo1

---

## ⭐ Se esse projeto te ajudou

Deixe uma estrela no repositório ⭐
Isso ajuda muito na visibilidade!

---
