<p align="center">
  <b>🌐 Choose your language · Escolha o idioma</b><br/><br/>
  <img src="https://img.shields.io/badge/✓_Português-atual-1F6FEB?style=for-the-badge" alt="Português (atual)"/>
  <a href="README.en.md"><img src="https://img.shields.io/badge/English-read_in_English_→-2EA043?style=for-the-badge" alt="Read in English"/></a>
</p>

<div align="center">

<img width="100%" src="docs/img/pc_pt_hero.svg" alt="Planos de Corte Automático"/>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=19&pause=1200&color=58A6FF&center=true&vCenter=true&width=820&lines=Cada+corte+sugerido+com+o+dado+que+o+justifica%3BFIFO+explicado%3A+dias+parados+e+margem%3BMenos+sobra+com+cutting+stock%3BPlano+em+e-mail+organizado+no+Outlook" alt=""/>
</p>


![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![R](https://img.shields.io/badge/R-4.6-276DC3?style=for-the-badge&logo=r&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![n8n](https://img.shields.io/badge/n8n-Automa%C3%A7%C3%A3o-EA4B71?style=for-the-badge&logo=n8n&logoColor=white)
![Status](https://img.shields.io/badge/Status-Em%20desenho-F9A825?style=for-the-badge)

**Sistema que escolhe a bobina ou a sobra, monta o plano de corte e entrega o e-mail organizado, sempre mostrando o porquê de cada sugestão com dados.**

</div>

---

<img width="100%" src="docs/img/pc_pt_sec_1.svg" alt=""/>

## 🎯 O que o sistema faz

O sistema transforma a escolha da bobina e dos itens a cortar, hoje feita à mão e enviada em e-mail de texto livre, em um fluxo conferido e rastreável:

- Trata o estoque exportado do ERP e mostra uma tabela limpa, com o tipo e a idade de cada lote.
- Sugere o lote pelo **FIFO** (o mais antigo primeiro) e **explica a sugestão com dados**: dias parados e o que o histórico de vendas mostra sobre a margem nessa faixa de tempo.
- Confere quais itens podem sair de cada bobina: espessura com tolerância, material e ligação cadastrada.
- Calcula as faixas, os pesos e as passadas, e desenha o plano.
- Envia o plano em **e-mail organizado**, com o desenho das faixas, em rascunho no Outlook.
- Combina, entre os pedidos em aberto, o conjunto de itens que **deixa menos sobra** (cutting stock).

---

<img width="100%" src="docs/img/pc_pt_sec_2.svg" alt=""/>

## ⏱️ Impacto: antes × depois

| Tarefa | ⏳ Antes | ⚡ Depois | 📉 Ganho |
|---|---|---|---|
| Acompanhar um plano de corte | Processo muito segmentado, com a etapa atual difícil de enxergar | Processo integrado, com a etapa atual **fácil de ver e entender** (fluxo em duas fases) | 🧭 Do segmentado ao integrado |

> Sem tempo medido: o ganho aqui é de **qualidade, visibilidade e integração**.

---

<img width="100%" src="docs/img/pc_pt_sec_3.svg" alt=""/>

## 🔄 Antes e depois

### Estoque: da exportação crua à tabela tratada
O tratamento em R padroniza os nomes, classifica o tipo pelo código, mantém só o que tem saldo e calcula os dias em estoque. Acima de 180 dias, o aviso aparece em amarelo.

![Antes e depois do estoque](docs/imagens/antes-depois-estoque.png)

### Escolha do lote: da memória ao FIFO com o porquê
Cada sugestão mostra os dias parados e a leitura do lote: sugerido, parado há mais de 180 dias, saldo residual ou mais novo.

![Antes e depois da escolha do lote](docs/imagens/antes-depois-lote.png)

### Plano: do e-mail de texto livre ao e-mail organizado
Bobina, lote, desenho das faixas, pesos, passadas e observações no mesmo lugar, conferidos antes do envio.

![Antes e depois do e-mail](docs/imagens/antes-depois-email.png)

### Item novo: da instrução solta à receita de corte
As preparações, larguras, tolerância, máximo por rolo e passadas ficam cadastrados uma vez; depois o item só pede bobina e quantidade.

![Antes e depois da receita](docs/imagens/antes-depois-receita.png)

### Aproveitamento: de um item por bobina à combinação com menos sobra
Entre os pedidos em aberto compatíveis com a bobina, o sistema procura o conjunto de larguras que mais se aproxima do total disponível.

![Antes e depois do aproveitamento](docs/imagens/antes-depois-aproveitamento.png)

> As imagens usam dados fictícios, só para ilustrar o formato.

---

<img width="100%" src="docs/img/pc_pt_sec_4.svg" alt=""/>

## 🧭 Fluxo em duas fases

<p align="center">
  <img src="docs/img/mm_README_1.svg" alt="Diagrama 1"/>
</p>

<p align="center">
  <img src="docs/img/mm_README_2.svg" alt="Diagrama 2"/>
</p>

---

<img width="100%" src="docs/img/pc_pt_sec_5.svg" alt=""/>

## ✨ Recursos

| Recurso | Situação |
|---|---|
| Estoque tratado, com tipo e dias em estoque | **Atual** |
| Aviso amarelo para lotes parados há mais de 180 dias | **Atual** |
| Itens que podem sair de cada bobina | **Atual** |
| Plano de corte com desenho, pesos e passadas | **Atual** |
| Sugestão FIFO com o porquê, baseada em dados | **Atual** |
| E-mail organizado em rascunho no Outlook | **Atual** |
| Cadastro de item novo com receita de corte | **Atual** |
| Cutting stock sobre os pedidos em aberto | Futuro |
| Estoque e pedidos puxados do ERP por automação | Futuro |
| Pedido, OF e plano ligados, com o plano gravado no ERP | Futuro |

---

<img width="100%" src="docs/img/pc_pt_sec_6.svg" alt=""/>

## 🏗️ Arquitetura

<p align="center">
  <img src="docs/img/mm_README_3.svg" alt="Diagrama 3"/>
</p>

Camadas independentes: a interface não conhece a regra de negócio, e a regra não conhece a origem dos dados. O tratamento em R pode ser trocado por uma chamada automática sem mudar o resto.

---

<img width="100%" src="docs/img/pc_pt_sec_7.svg" alt=""/>

## 🛠️ Tecnologias

| Tecnologia | Aplicação no projeto |
|---|---|
| **R** (`readxl`, `janitor`, `dplyr`, `openxlsx`) | Leitura da exportação do ERP, limpeza, classificação do tipo, cálculo dos dias em estoque e planilha limpa de saída |
| **Python 3.12** | Regras de negócio, FIFO, compatibilidade e cálculo do plano |
| **PySide6** | Interface desktop |
| **n8n** | Fase 2: busca automática dos dados no ERP e disparo do fluxo |
| **Outlook** | Rascunho do e-mail organizado para o PCP |
| **Mermaid** | Diagramas de fluxo e arquitetura |

---

<details>
<summary><b>📐 Regras de negócio consideradas</b></summary>

- **Saldo (R)** é o peso que vale para ver se dá para cortar.
- **Tipo pelo código:** bobina, sobra, capa, retalho e refilo.
- **Código da bobina = tipo de bobina** (material, espessura e largura); o **lote** é a bobina física.
- **N.Nº** é o código interno do item; o código do cliente é como o item é tratado no parceiro, e, quando o item chega sem código, o N.Nº vale para os dois.
- **FIFO** nas sobras e nas bobinas: o lote mais antigo é sugerido primeiro, com a justificativa em dados.
- **Compatibilidade:** espessura dentro da tolerância do item, material e norma aceitos.
- **Estimativa de pesos e passadas:** o peso da faixa é proporcional à largura; as passadas saem do peso dividido pelo máximo por rolo.
- **Status do plano:** Rascunho → Enviado; quem monta e aprova é o diretor comercial.

</details>

<details>
<summary><b>🧮 Como o aproveitamento é calculado</b></summary>

O cutting stock procura, entre os itens compatíveis com a bobina, o conjunto de larguras cuja soma mais se aproxima da largura disponível, descontando o refilo mínimo. Cada faixa de uma passada tem o mesmo comprimento, então o peso acompanha a largura. As restrições previstas: peso máximo por rolo, saldo finito da bobina, tolerâncias, número de facas e regras de compatibilidade por cliente.

</details>

---

<img width="100%" src="docs/img/pc_pt_sec_8.svg" alt=""/>

## 🗺️ Roteiro

- [x] Explorar o estoque do ERP e definir o tratamento em R
- [x] Mapear a planilha bobina e item e a relação entre bobinas e itens
- [x] Definir as telas e o fluxo de informações
- [x] Tela de estoque tratado e importação da exportação
- [x] Escolha da bobina e conferência dos itens
- [x] Plano de corte com desenho, pesos e passadas
- [x] Sugestão FIFO com o porquê
- [x] E-mail organizado em rascunho no Outlook
- [x] Cadastro de item novo com receita de corte
- [x] Cutting stock sobre os pedidos em aberto
- [x] Controle dos planos gerados (montado, enviado e cortado, com data)
- [x] Premissas visíveis no programa: cada valor assumido aparece com aviso até o comercial/PCP concordar ou não
- [x] Quadro de produção (A cortar, Em corte, Cortados), folha em PDF e modo parede para TV
- [x] Programa empacotado em executável para Windows
- [ ] Automação com o ERP e o n8n

---

<div align="center">

**Menos texto solto, menos sobra parada: cada corte sugerido com o dado que o justifica.**

</div>

<p align="center">
  <img width="100%" src="docs/img/pc_rodape.svg" alt=""/>
</p>
