# CardioIA — Fase 4: Visão Computacional no ECG

**Aluno:** Diego Filipe Pereira de Araujo — RM567064
**Curso:** Bacharelado em Inteligência Artificial — FIAP ON (2º ano)
**Entrega:** Fase 4 — pré-processamento de imagens médicas, CNN do zero, Transfer Learning e protótipo de apresentação

**Notebooks no Google Colab:**
- Parte 1: https://colab.research.google.com/github/theantimatter/FIAP-ON-AI/blob/main/Fase_04/parte1_preprocessamento/parte1_preprocessamento.ipynb
- Parte 2: https://colab.research.google.com/github/theantimatter/FIAP-ON-AI/blob/main/Fase_04/parte2_cnn/parte2_cnn.ipynb

---

## Sobre esta entrega

As fases anteriores trabalharam com o que o paciente **diz** (Fase 2, relatos e frases) e com o que ele **mede** (Fase 3, sinais vitais do wearable). Esta fase olha para o **exame**: um eletrocardiograma em imagem, classificado por uma rede convolucional.

A base é a mesma escolhida na Fase 1 para a parte visual: o **ECG Images dataset of Cardiac Patients** (Mendeley Data, CC BY 4.0), com ECGs reais de 12 derivações em 4 classes. Na Fase 1 ela foi documentada e o pré-processamento ficou planejado; aqui ele é executado sobre a base completa.

| Parte | Pergunta que responde | Entregável |
|---|---|---|
| **1 — Pré-processamento** | *Como transformar 928 JPEGs em uma entrada confiável para a rede?* | notebook + relatório |
| **2 — Classificação com CNN** | *Uma rede do zero ou uma VGG16 pré-treinada? Qual erra menos onde importa?* | notebook + prints das métricas + laudo simulado |
| **Protótipo** | *Como o resultado chega a quem faz a triagem?* | aplicação web em Flask |

---

## Estrutura

```
Fase_04/
├── README.md                              este documento
├── atividade.md                           enunciado da fase
├── mapa_mental.png                        mapa mental do PBL
├── links.txt                              links de entrega
├── parte1_preprocessamento/
│   ├── parte1_preprocessamento.ipynb      download, deduplicação, pipeline e divisão
│   ├── RELATORIO.pdf                      relatório curto com etapas e justificativas
│   └── figuras/                           imagens usadas no relatório
├── parte2_cnn/
│   ├── parte2_cnn.ipynb                   CNN do zero, VGG16, avaliação e laudo simulado
│   └── prints/                            curvas, matrizes de confusão, F1 e laudos
└── prototipo/
    ├── app.py                             aplicação Flask
    ├── templates/index.html               página de upload e resultado
    ├── modelos/                           modelos treinados na Parte 2
    ├── requirements.txt
    └── prints/                            telas do protótipo
```

As imagens (615 MB) e o `.npz` pré-processado não são versionados: o notebook da Parte 1 baixa a base direto da fonte e gera tudo de novo.

## Como reproduzir

**Google Colab.** Abrir a Parte 1 pelo link acima e executar tudo; ela monta o Google Drive e grava `cardioia_fase4/ecg_preprocessado.npz`. Em seguida, abrir a Parte 2 (de preferência com GPU) e executar tudo.

**Localmente:**

```bash
pip install tensorflow scikit-learn pandas matplotlib pillow jupyter flask

cd Fase_04/parte1_preprocessamento && jupyter nbconvert --to notebook --execute --inplace parte1_preprocessamento.ipynb
cd ../parte2_cnn && jupyter nbconvert --to notebook --execute --inplace parte2_cnn.ipynb
cd ../prototipo && python app.py          # http://localhost:5050
```

---

## Parte 1 — Pré-processamento

Relatório completo: [`parte1_preprocessamento/RELATORIO.pdf`](parte1_preprocessamento/RELATORIO.pdf)

O achado mais importante veio antes de qualquer tratamento de imagem. Comparando os arquivos pelo hash SHA-256, **dos 928 arquivos só 491 são imagens diferentes**. A classe de infarto agudo tem apenas **30 exames**, cada um repetido 8 vezes. Dividir treino e teste sem deduplicar colocaria cópias da mesma imagem nos dois lados, e a acurácia não mediria nada.

| Classe | Arquivos | Imagens únicas | Treino | Validação | Teste |
|---|---:|---:|---:|---:|---:|
| Normal | 284 | 142 | 85 | 28 | 29 |
| Batimento anormal | 233 | 233 | 140 | 46 | 47 |
| Infarto agudo | 239 | **30** | 18 | 6 | 6 |
| Histórico de infarto | 172 | 86 | 51 | 18 | 17 |
| **Total** | **928** | **491** | **294** | **98** | **99** |

O pipeline de cada imagem: **recorte** do cabeçalho e do rodapé (dados do paciente e frequência cardíaca impressa pelo aparelho) → **tons de cinza** → **binarização** (remove a grade milimetrada) → **inversão** (traçado = 1) → **redimensionamento** para 384 × 224, mantendo a proporção do papel → **normalização** 0–1 → **conversão** para um `.npz` único. Divisão **60/20/20 estratificada**, sem nenhuma imagem repetida entre os conjuntos.

![Etapas do pré-processamento](parte1_preprocessamento/figuras/etapas.png)

## Parte 2 — Classificação com CNN

Cada conjunto tem uma função: as duas redes são treinadas no **treino**, o modelo do protótipo é escolhido na **validação** e o **teste** é usado uma única vez, no fim, para medir as duas.

| | CNN simples (do zero) | VGG16 (transfer learning) |
|---|---:|---:|
| Arquitetura | 4 blocos conv + max pooling, global max pooling, dropout | VGG16 do ImageNet congelada + camada densa nova |
| Parâmetros treinados | 105.668 | 2.052 (sobre 14,7 milhões congelados) |
| F1 macro — validação | 0,802 | **0,837** |
| Infartos classificados como normal — validação | **1** | 4 |
| Acurácia — teste | **91,9%** | 82,8% |
| Precisão / recall (macro) — teste | **0,927 / 0,886** | 0,785 / 0,725 |
| F1 macro — teste | **0,904** | 0,746 |
| Recall infarto agudo — teste | **0,833** (5 de 6) | 0,500 (3 de 6) |
| Infartos classificados como normal — teste | **1** | 8 |

As duas redes usam **pesos por classe** para compensar o desbalanceamento (peso 4,08 para o infarto agudo contra 0,52 para o batimento anormal) e **early stopping** na perda de validação. Na VGG16, como a base fica congelada, ela roda uma única vez sobre as imagens (extração de features) e só a camada nova é treinada.

**Critério de escolha, definido antes de olhar o teste:** menos infartos (agudos ou prévios) classificados como normal, que é o erro que tira o paciente da fila; F1 macro como desempate. Na validação a VGG16 tinha F1 maior, mas mandou 4 infartos para "Normal" contra 1 da CNN, e **a CNN simples foi a escolhida**. O teste confirmou: 1 contra 8 erros perigosos, nenhum infarto agudo da CNN classificado como normal e F1 macro de 0,904 contra 0,746.

A inversão do F1 entre validação e teste mostra que, com cerca de 100 imagens por conjunto, diferenças de alguns pontos nas métricas agregadas variam de amostra para amostra. O sinal estável é o dos erros perigosos, que se repetiu nos dois conjuntos. A explicação provável é a distância entre os domínios: os filtros da VGG16 foram aprendidos em fotos, e um ECG binarizado é um desenho de linha fina; a rede pequena aprendeu todos os seus filtros para essa tarefa.

| | |
|---|---|
| ![Matriz de confusão da CNN simples](parte2_cnn/prints/03_matriz_cnn_simples.png) | ![Matriz de confusão da VGG16](parte2_cnn/prints/04_matriz_vgg16.png) |
| *CNN simples: nenhum infarto agudo como normal* | *VGG16: 8 infartos (agudos ou prévios) como normal* |

![F1 por classe](parte2_cnn/prints/05_f1_por_classe.png)

Os relatórios de classificação completos (precisão, recall e F1 por classe, na validação e no teste) estão em [`parte2_cnn/prints/10_metricas.png`](parte2_cnn/prints/10_metricas.png). Os demais prints (curvas de treino e laudos simulados) estão na mesma pasta.

## Protótipo

Uma página em Flask ([`prototipo/app.py`](prototipo/app.py)) recebe a imagem de um ECG, aplica o mesmo pipeline da Parte 1 e mostra:

- a **classe sugerida** e a confiança, com a cor da prioridade (vermelho para infarto agudo);
- a **recomendação de triagem** para a classe;
- a **probabilidade de cada classe** em barras;
- o exame **sem o cabeçalho**, que não volta para a tela, e a imagem exatamente como a rede a vê.

Abaixo de 60% de confiança o resultado é **inconclusivo** e o exame vai para leitura do cardiologista, sem classe sugerida.

| | |
|---|---|
| ![Infarto agudo](prototipo/prints/02_infarto_agudo.png) | ![Inconclusivo](prototipo/prints/04_inconclusivo.png) |
| *Infarto agudo identificado: avaliação imediata* | *Confiança abaixo de 60%: encaminhado ao cardiologista* |

Um arquivo que não é imagem recebe uma mensagem de erro em vez de quebrar a página. O mesmo laudo simulado existe dentro do notebook da Parte 2 (seção 6), para quem roda tudo pelo Colab.

---

## Limites desta versão

- **30 exames reais de infarto agudo, 6 no teste.** Cada erro nessa classe muda o recall em 17 pontos; os números dela indicam uma direção, não uma medida precisa.
- **Um hospital, um aparelho.** O recorte é fixo para o layout do EDAN SE-3, e a rede nunca viu um ECG de outro equipamento. Os vieses de população registrados na Fase 1 continuam valendo.
- **VGG16 sem fine-tuning.** Liberar o último bloco convolucional provavelmente reduziria a diferença para a CNN simples, ao custo de mais risco de sobreajuste com 294 imagens de treino.
- **A base não tem identificador de paciente.** A deduplicação garante que nenhuma imagem se repete entre os conjuntos, mas não dá para descartar que exames diferentes de um mesmo paciente estejam em conjuntos diferentes.
- Os números são de uma execução em CPU com operações determinísticas. Rodar no Colab com GPU pode dar números um pouco diferentes, por outra ordem de operações em ponto flutuante.
- O sistema **ordena a fila de leitura**. Ele não substitui o laudo e não libera paciente.

## Referências

1. KHAN, A. H. **ECG Images dataset of Cardiac Patients**. Mendeley Data, v. 2, 2021. DOI: [10.17632/gwbz3fsgp8.2](https://doi.org/10.17632/gwbz3fsgp8.2)
2. SIMONYAN, K.; ZISSERMAN, A. **Very Deep Convolutional Networks for Large-Scale Image Recognition**. arXiv:1409.1556, 2014.
3. CHOLLET, F. et al. **Keras**. https://keras.io
4. Entrega da Fase 1 do CardioIA, com a documentação da base e dos vieses: [`Fase_01/README.md`](../Fase_01/README.md)
