# Parte 1 — Pré-processamento e organização das imagens

**Aluno:** Diego Filipe Pereira de Araujo — RM567064
**Notebook:** [`parte1_preprocessamento.ipynb`](parte1_preprocessamento.ipynb)

---

## 1. Dataset escolhido

**ECG Images dataset of Cardiac Patients** (Mendeley Data, DOI [10.17632/gwbz3fsgp8.2](https://doi.org/10.17632/gwbz3fsgp8.2), CC BY 4.0). São eletrocardiogramas reais de 12 derivações em 4 classes: normal, batimento anormal, infarto agudo do miocárdio e histórico de infarto.

É a mesma base escolhida na Fase 1 para a parte visual do CardioIA. Lá ela foi documentada (origem, licença, vieses, privacidade) e as etapas de pré-processamento ficaram planejadas. Aqui elas são executadas, agora com a base completa em vez da amostra de 128 imagens. O ECG continua sendo a escolha certa para um projeto de cardiologia: é o exame de primeira linha, barato e presente em qualquer UBS. Um raio-X de tórax, como o NIH sugerido no enunciado, fala mais de pulmão do que de coração.

## 2. Inventário: 928 arquivos, 491 imagens

Antes de qualquer tratamento, o notebook calcula o hash SHA-256 de cada arquivo. O resultado mudou a forma de trabalhar com a base:

| Classe | Arquivos | Imagens únicas | Cópias |
|---|---:|---:|---:|
| Normal | 284 | 142 | 142 |
| Batimento anormal (HB) | 233 | 233 | 0 |
| Infarto agudo (MI) | 239 | **30** | 209 |
| Histórico de infarto (PMI) | 172 | 86 | 86 |
| **Total** | **928** | **491** | **437** |

A classe de infarto agudo tem só **30 exames**, cada um repetido 8 vezes com nomes diferentes. Se a divisão fosse feita sobre os 928 arquivos, cópias da mesma imagem cairiam no treino e no teste, e o modelo seria avaliado em exames que já viu. A acurácia sairia alta e sem significado. Por isso a **deduplicação vem antes da divisão**. A amostra de 128 imagens da Fase 1, que pegou os arquivos em ordem alfabética, também continha cópias na classe de infarto agudo.

Nenhum hash aparece em duas classes, então os rótulos são consistentes. O preço da deduplicação é o desbalanceamento (233 contra 30), tratado na Parte 2 com pesos por classe.

## 3. Pipeline

![Etapas do pré-processamento](figuras/etapas.png)

| Etapa | Escolha | Justificativa |
|---|---|---|
| **Recorte** | caixa fixa (70, 290, 2170, 1510) em imagens de 2213 × 1572 | Todas as imagens saíram do mesmo aparelho e têm o mesmo layout. O cabeçalho traz ID do exame, sexo, data e hora (pseudoidentificadores, ver Fase 1); o rodapé traz a frequência cardíaca calculada pelo aparelho, uma pista que não vem do traçado. |
| **Conversão para tons de cinza** | RGB (3 canais) → L (1 canal) | A cor não carrega informação clínica. A entrada fica com um terço do tamanho. |
| **Binarização** | limiar 128 | A grade rosa é clara e some; o traçado preto fica. A grade é igual em todas as imagens, então só acrescentaria ruído. |
| **Inversão** | traçado = 1, fundo = 0 | A informação fica nos valores altos e o preenchimento com zero (padding das convoluções, aumento de dados) coincide com o fundo. |
| **Redimensionamento** | 2100 × 1220 → **384 × 224** | Mantém a proporção do papel (~1,7) em vez de esmagar o exame num quadrado. 224 de altura é a resolução nativa da VGG16. O filtro BOX faz a média dos pixels, então a linha fina vira um traço cinza e não desaparece. |
| **Normalização** | 0–255 → 0–1, `float32` | Escala esperada pelas redes neurais. Na VGG16, uma camada do próprio modelo converte de volta para a escala do ImageNet. |
| **Conversão de formato** | JPEG → array NumPy em `.npz` comprimido | Um arquivo único de 12 MB com imagens, rótulos, nomes de origem e índices dos conjuntos. A Parte 2 carrega tudo numa linha e qualquer previsão pode ser rastreada até o arquivo original. |

## 4. Divisão em conjuntos

Divisão **60 / 20 / 20, estratificada**, com `random_state=42`:

| Classe | Treino | Validação | Teste |
|---|---:|---:|---:|
| Normal | 85 | 28 | 29 |
| Batimento anormal | 140 | 46 | 47 |
| Infarto agudo | 18 | 6 | 6 |
| Histórico de infarto | 51 | 18 | 17 |
| **Total** | **294** | **98** | **99** |

O 70/15/15 mais comum deixaria 4 ou 5 exames de infarto agudo no teste; com 20% são 6. A estratificação garante a mesma proporção de classes nos três conjuntos. O notebook confere no final que nenhum hash aparece em mais de um conjunto.

## 5. Limitações

- **6 exames de infarto agudo no teste** é pouco: cada erro muda o recall dessa classe em 17 pontos. Os números dessa classe devem ser lidos como indicação, não como medida precisa.
- O recorte fixo só funciona para o layout do EDAN SE-3. ECGs de outro aparelho precisariam de detecção automática da área do traçado.
- A base continua com os vieses registrados na Fase 1: um único hospital, um único aparelho, população do sul da Ásia.
