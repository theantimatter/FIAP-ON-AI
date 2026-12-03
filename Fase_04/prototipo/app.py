"""
CardioIA - Fase 4 | Prototipo: classificacao de ECG em uma pagina web.

O usuario envia a imagem de um ECG (mesmo formato da base Mendeley) e recebe a
classe sugerida, a probabilidade de cada classe e a recomendacao de triagem.

Uso:
  pip install flask tensorflow pillow numpy
  python app.py            -> http://localhost:5050
"""

import base64
import io
from pathlib import Path

import numpy as np
from flask import Flask, render_template, request
from PIL import Image, UnidentifiedImageError

import keras

PASTA = Path(__file__).resolve().parent

# Mesmo pipeline da Parte 1: recorte, cinza, binarizacao invertida, 384 x 224, 0-1.
RECORTE = (70, 290, 2170, 1510)
LARGURA, ALTURA = 384, 224
LIMIAR = 128

CLASSES = [
    ("Normal", "Sem achado prioritário. Seguir o fluxo normal de laudo.", "baixa"),
    ("Batimento anormal", "Possível arritmia. Priorizar a leitura do cardiologista.", "media"),
    ("Infarto agudo", "Suspeita de infarto agudo. Encaminhar para avaliação IMEDIATA.", "alta"),
    ("Histórico de infarto", "Padrão compatível com infarto prévio. Correlacionar com o histórico.", "media"),
]
LIMIAR_CONFIANCA = 0.60


def preprocessar(imagem):
    if imagem.size != (2213, 1572):
        # Imagens de outro tamanho sao escaladas para o layout do EDAN SE-3 antes do recorte.
        imagem = imagem.resize((2213, 1572))
    cinza = imagem.crop(RECORTE).convert("L")
    binaria = Image.fromarray(np.where(np.asarray(cinza) < LIMIAR, 255, 0).astype(np.uint8))
    reduzida = binaria.resize((LARGURA, ALTURA), Image.BOX)
    return np.asarray(reduzida, dtype=np.float32) / 255.0


def em_base64(imagem):
    buffer = io.BytesIO()
    imagem.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


app = Flask(__name__)
# CNN simples da Parte 2, escolhida na validacao: menos infartos classificados como normal que a VGG16.
modelo = keras.models.load_model(PASTA / "modelos" / "cnn_simples.keras")


@app.route("/", methods=["GET", "POST"])
def inicio():
    if request.method == "GET" or "exame" not in request.files:
        return render_template("index.html")

    arquivo = request.files["exame"]
    try:
        original = Image.open(arquivo.stream).convert("RGB")
    except UnidentifiedImageError:
        return render_template("index.html", erro="O arquivo enviado não é uma imagem válida."), 400
    entrada = preprocessar(original)
    probabilidades = modelo.predict(entrada[np.newaxis, ..., np.newaxis], verbose=0)[0]
    melhor = int(probabilidades.argmax())
    nome, recomendacao, prioridade = CLASSES[melhor]

    resultado = {
        "arquivo": arquivo.filename,
        "inconclusivo": probabilidades[melhor] < LIMIAR_CONFIANCA,
        "classe": nome,
        "confianca": probabilidades[melhor],
        "recomendacao": recomendacao,
        "prioridade": prioridade,
        "barras": sorted(((c[0], p) for c, p in zip(CLASSES, probabilidades)), key=lambda b: -b[1]),
        # O cabecalho (ID, sexo, data do exame) nao volta para a tela.
        "original": em_base64(original.resize((2213, 1572)).crop(RECORTE).resize((700, 408))),
        "processada": em_base64(Image.fromarray((entrada * 255).astype(np.uint8))),
    }
    return render_template("index.html", r=resultado)


if __name__ == "__main__":
    app.run(debug=False, port=5050)
