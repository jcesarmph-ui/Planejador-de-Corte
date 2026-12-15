<p align="center">
  <b>🌐 Choose your language · Escolha o idioma</b><br/><br/>
  <img src="https://img.shields.io/badge/✓_English-current-1F6FEB?style=for-the-badge" alt="English (current)"/>
  <a href="README.md"><img src="https://img.shields.io/badge/Português-clique_para_ler_→-2EA043?style=for-the-badge" alt="Ler em português"/></a>
</p>

<div align="center">

<img width="100%" src="docs/img/pc_en_hero.svg" alt="Automatic Cutting Plans"/>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=19&pause=1200&color=58A6FF&center=true&vCenter=true&width=820&lines=Every+suggested+cut+backed+by+data%3BFIFO+explained%3A+idle+days+and+margin%3BLess+scrap+with+cutting+stock%3BPlan+as+an+organized+Outlook+email" alt=""/>
</p>


![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![R](https://img.shields.io/badge/R-4.6-276DC3?style=for-the-badge&logo=r&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![n8n](https://img.shields.io/badge/n8n-Automation-EA4B71?style=for-the-badge&logo=n8n&logoColor=white)
![Status](https://img.shields.io/badge/Status-In%20design-F9A825?style=for-the-badge)

**A system that picks the coil or the remnant, builds the cutting plan and delivers an organized email, always showing the data behind each suggestion.**

</div>

---

<img width="100%" src="docs/img/pc_en_sec_1.svg" alt=""/>

## 🎯 What the system does

The system turns the choice of coil and items to cut, done by hand today and sent in a free-text email, into a checked and traceable flow:

- Processes the stock exported from the ERP and shows a clean table, with the type and age of each lot.
- Suggests the lot by **FIFO** (oldest first) and **explains the suggestion with data**: days idle and what the sales history shows about margin in that age range.
- Checks which items can come out of each coil: thickness within tolerance, material and registered link.
- Calculates the strips, weights and passes, and draws the plan.
- Sends the plan as an **organized email**, with the drawing of the strips, as an Outlook draft.
- Combines, among the open orders, the set of items that **leaves the least scrap** (cutting stock).

---

<img width="100%" src="docs/img/pc_en_sec_2.svg" alt=""/>

## ⏱️ Impact: before × after

| Task | ⏳ Before | ⚡ After | 📉 Gain |
|---|---|---|---|
| Following a cutting plan | A highly fragmented process, with the current step hard to see | An integrated process, with the current step **easy to see and understand** (two-phase flow) | 🧭 From fragmented to integrated |

> No time measured: the gain here is in **quality, visibility and integration**.

---

<img width="100%" src="docs/img/pc_en_sec_3.svg" alt=""/>

## 🔄 Before and after

### Stock: from the raw export to the processed table
The R processing standardizes the names, classifies the type by code, keeps only what has balance and calculates the days in stock. Above 180 days, the warning shows in yellow.

![Before and after of the stock](docs/imagens/antes-depois-estoque.png)

### Lot choice: from memory to FIFO with the reason why
Each suggestion shows the idle days and the reading of the lot: suggested, idle for over 180 days, residual balance or newer.

![Before and after of the lot choice](docs/imagens/antes-depois-lote.png)

### Plan: from the free-text email to the organized email
Coil, lot, strip drawing, weights, passes and notes in the same place, checked before sending.

![Before and after of the email](docs/imagens/antes-depois-email.png)

### New item: from loose instructions to a cutting recipe
Preparations, widths, tolerance, maximum per roll and passes are registered once; afterwards the item only asks for the coil and the quantity.

![Before and after of the recipe](docs/imagens/antes-depois-receita.png)

### Yield: from one item per coil to the combination with the least scrap
Among the open orders compatible with the coil, the system looks for the set of widths that comes closest to the total available.

![Before and after of the yield](docs/imagens/antes-depois-aproveitamento.png)

> The images use fictitious data, only to illustrate the format.

---

<img width="100%" src="docs/img/pc_en_sec_4.svg" alt=""/>

## 🧭 Two-phase flow

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1f6feb','primaryTextColor':'#ffffff','primaryBorderColor':'#ffffff','lineColor':'#d4a373','secondaryColor':'#8957e5','tertiaryColor':'#2ea043','fontSize':'15px','cScale0':'#1f6feb','cScale1':'#8957e5','cScale2':'#2ea043','cScale3':'#db2777','cScale4':'#0ea5a5','cScale5':'#f59e0b','cScale6':'#ef4444','cScale7':'#64748b','cScaleLabel0':'#fff','cScaleLabel1':'#fff','cScaleLabel2':'#fff','cScaleLabel3':'#fff','cScaleLabel4':'#fff','cScaleLabel5':'#fff','cScaleLabel6':'#fff','cScaleLabel7':'#fff'}}}%%
flowchart LR
    subgraph F1["Phase 1 · manual (current features)"]
        A1[ERP exports the stock] --> A2[Agreed folder]
        A2 --> A3[Processing in R]
        A3 --> A4[Program: clean stock, FIFO and plan]
        A4 --> A5[Outlook draft]
    end
    subgraph F2["Phase 2 · automatic (future features)"]
        B1[ERP via API] --> B2[n8n]
        B2 --> B3[Processing in R]
        B3 --> B4[Program: always-current stock and cutting stock]
        B4 --> B5[Plan goes back to the ERP and email to PCP]
    end
    classDef cor0 fill:#1f6feb,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor1 fill:#8957e5,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor2 fill:#2ea043,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor3 fill:#db2777,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor4 fill:#0ea5a5,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor5 fill:#f59e0b,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor6 fill:#ef4444,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor7 fill:#64748b,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    class A1 cor0
    class A2 cor1
    class A3 cor2
    class A4 cor3
    class A5 cor4
    class B1 cor5
    class B2 cor6
    class B3 cor7
    class B4 cor0
    class B5 cor1
```

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1f6feb','primaryTextColor':'#ffffff','primaryBorderColor':'#ffffff','lineColor':'#d4a373','secondaryColor':'#8957e5','tertiaryColor':'#2ea043','fontSize':'15px','cScale0':'#1f6feb','cScale1':'#8957e5','cScale2':'#2ea043','cScale3':'#db2777','cScale4':'#0ea5a5','cScale5':'#f59e0b','cScale6':'#ef4444','cScale7':'#64748b','cScaleLabel0':'#fff','cScaleLabel1':'#fff','cScaleLabel2':'#fff','cScaleLabel3':'#fff','cScaleLabel4':'#fff','cScaleLabel5':'#fff','cScaleLabel6':'#fff','cScaleLabel7':'#fff'}}}%%
flowchart LR
    P[Customer order] --> E[Order in the ERP] --> O[OF created]
    O --> S[Cut suggestion: FIFO and cutting stock]
    S --> V[Approval by the sales director]
    V --> M[Structured plan and email to PCP]
    M --> X[Execution and write-off; the remnant returns to stock]
    classDef cor0 fill:#1f6feb,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor1 fill:#8957e5,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor2 fill:#2ea043,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor3 fill:#db2777,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor4 fill:#0ea5a5,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor5 fill:#f59e0b,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor6 fill:#ef4444,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor7 fill:#64748b,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    class P cor0
    class E cor1
    class O cor2
    class S cor3
    class V cor4
    class M cor5
    class X cor6
```

---

<img width="100%" src="docs/img/pc_en_sec_5.svg" alt=""/>

## ✨ Features

| Feature | Status |
|---|---|
| Processed stock, with type and days in stock | **Current** |
| Yellow warning for lots idle for over 180 days | **Current** |
| Items that can come out of each coil | **Current** |
| Cutting plan with drawing, weights and passes | **Current** |
| FIFO suggestion with the reason why, based on data | **Current** |
| Organized email as an Outlook draft | **Current** |
| New item registration with a cutting recipe | **Current** |
| Cutting stock over the open orders | Future |
| Stock and orders pulled from the ERP by automation | Future |
| Order, OF and plan linked, with the plan saved in the ERP | Future |

---

<img width="100%" src="docs/img/pc_en_sec_6.svg" alt=""/>

## 🏗️ Architecture

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1f6feb','primaryTextColor':'#ffffff','primaryBorderColor':'#ffffff','lineColor':'#d4a373','secondaryColor':'#8957e5','tertiaryColor':'#2ea043','fontSize':'15px','cScale0':'#1f6feb','cScale1':'#8957e5','cScale2':'#2ea043','cScale3':'#db2777','cScale4':'#0ea5a5','cScale5':'#f59e0b','cScale6':'#ef4444','cScale7':'#64748b','cScaleLabel0':'#fff','cScaleLabel1':'#fff','cScaleLabel2':'#fff','cScaleLabel3':'#fff','cScaleLabel4':'#fff','cScaleLabel5':'#fff','cScaleLabel6':'#fff','cScaleLabel7':'#fff'}}}%%
flowchart TB
    UI[PySide6 interface] --> RG[Rules: FIFO, compatibility, strips, passes]
    RG --> DD[(Processed data)]
    R[Processing in R] --> DD
    EX[ERP export] --> R
    N8[n8n] -.phase 2.-> EX
    classDef cor0 fill:#1f6feb,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor1 fill:#8957e5,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor2 fill:#2ea043,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor3 fill:#db2777,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor4 fill:#0ea5a5,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor5 fill:#f59e0b,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor6 fill:#ef4444,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    classDef cor7 fill:#64748b,stroke:#ffffff,stroke-width:1.5px,color:#ffffff
    class UI cor0
    class RG cor1
    class DD cor2
    class R cor3
    class EX cor4
    class N8 cor5
```

Independent layers: the interface knows nothing about the business rules, and the rules know nothing about where the data comes from. The R processing can be swapped for an automatic call without changing the rest.

---

<img width="100%" src="docs/img/pc_en_sec_7.svg" alt=""/>

## 🛠️ Technologies

| Technology | Use in the project |
|---|---|
| **R** (`readxl`, `janitor`, `dplyr`, `openxlsx`) | Reading the ERP export, cleaning, type classification, days-in-stock calculation and a clean output spreadsheet |
| **Python 3.12** | Business rules, FIFO, compatibility and plan calculation |
| **PySide6** | Desktop interface |
| **n8n** | Phase 2: automatic data retrieval from the ERP and flow trigger |
| **Outlook** | Draft of the organized email to PCP |
| **Mermaid** | Flow and architecture diagrams |

---

<details>
<summary><b>📐 Business rules considered</b></summary>

- **Balance (R)** is the weight that counts to see whether it can be cut.
- **Type by code:** coil, remnant, cover, offcut and trim.
- **Coil code = coil type** (material, thickness and width); the **lot** is the physical coil.
- **N.No** is the item's internal code; the customer code is how the item is handled at the partner, and, when the item arrives without a code, the N.No counts for both.
- **FIFO** on remnants and coils: the oldest lot is suggested first, with the justification in data.
- **Compatibility:** thickness within the item's tolerance, accepted material and standard.
- **Weight and pass estimates:** the strip weight is proportional to its width; the passes come from the weight divided by the maximum per roll.
- **Plan status:** Draft → Sent; the sales director builds and approves.

</details>

<details>
<summary><b>🧮 How the yield is calculated</b></summary>

Cutting stock looks, among the items compatible with the coil, for the set of widths whose sum comes closest to the available width, discounting the minimum trim. Every strip in a pass has the same length, so the weight follows the width. Planned constraints: maximum weight per roll, finite coil balance, tolerances, number of knives and per-customer compatibility rules.

</details>

---

<img width="100%" src="docs/img/pc_en_sec_8.svg" alt=""/>

## 🗺️ Roadmap

- [x] Explore the ERP stock and define the R processing
- [x] Map the coil and item spreadsheet and the relation between coils and items
- [x] Define the screens and the information flow
- [x] Processed stock screen and export import
- [x] Coil choice and item checking
- [x] Cutting plan with drawing, weights and passes
- [x] FIFO suggestion with the reason why
- [x] Organized email as an Outlook draft
- [x] New item registration with a cutting recipe
- [x] Cutting stock over the open orders
- [x] Control of generated plans (built, sent and cut, with date)
- [x] Assumptions visible in the program: each assumed value shows with a warning until sales/PCP agree or not
- [x] Production board (To cut, Cutting, Cut), PDF sheet and wall mode for a TV
- [x] Program packaged as a Windows executable
- [ ] Automation with the ERP and n8n

---

<div align="center">

**Less loose text, less idle scrap: every suggested cut backed by the data that justifies it.**

</div>

<p align="center">
  <img width="100%" src="docs/img/pc_rodape.svg" alt=""/>
</p>
