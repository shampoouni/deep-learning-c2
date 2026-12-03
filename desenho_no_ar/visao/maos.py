"""Visao computacional: captura e rastreamento da mao (MediaPipe Tasks).

Este modulo SO conhece visao computacional. Ele transforma a imagem em um
objeto `Mao` com informacoes ja interpretadas (dedos estendidos, distancia
da pinca). As regras da aplicacao ficam em logica.py.

Modelo: hand_landmarker.task (Google/MediaPipe), baixado na primeira execucao.
"""
import os
import urllib.request

import cv2
import numpy as np

URL_MODELO = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
              "hand_landmarker/float16/1/hand_landmarker.task")
CAMINHO_MODELO = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "hand_landmarker.task")

# (ponta, articulacao PIP) de indicador, medio, anelar e mindinho
DEDOS = ((8, 6), (12, 10), (16, 14), (20, 18))


class Mao:
    """Os 21 landmarks (em pixels) e medidas derivadas deles."""

    def __init__(self, pontos):
        self.pontos = pontos  # array (21, 2) em pixels
        # tamanho de referencia (punho -> base do dedo medio): torna as
        # medidas independentes da distancia da mao a camera
        self.tamanho = max(float(np.linalg.norm(pontos[0] - pontos[9])), 1.0)
        # um dedo esta estendido se a ponta esta mais longe do punho que o PIP
        self.dedos = tuple(
            bool(np.linalg.norm(pontos[t] - pontos[0]) >
                 np.linalg.norm(pontos[p] - pontos[0]))
            for t, p in DEDOS)

    @property
    def polegar(self):
        return self.pontos[4]

    @property
    def indicador(self):
        return self.pontos[8]

    @property
    def medio(self):
        return self.pontos[12]

    def distancia_pinca(self):
        """Distancia polegar-indicador normalizada pelo tamanho da mao."""
        return float(np.linalg.norm(self.pontos[4] - self.pontos[8])) / self.tamanho


class RastreadorMao:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision

        self._mp = mp
        if not os.path.exists(CAMINHO_MODELO):
            print("Baixando hand_landmarker.task (so na primeira execucao)...")
            urllib.request.urlretrieve(URL_MODELO, CAMINHO_MODELO)

        opcoes = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=CAMINHO_MODELO),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.6,
            min_tracking_confidence=0.5,
        )
        self._detector = vision.HandLandmarker.create_from_options(opcoes)

    def processar(self, frame_bgr, timestamp_ms):
        """Retorna um `Mao` ou None se nenhuma mao foi detectada."""
        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        imagem = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        resultado = self._detector.detect_for_video(imagem, int(timestamp_ms))
        if not resultado.hand_landmarks:
            return None
        pontos = np.array([[p.x * w, p.y * h]
                           for p in resultado.hand_landmarks[0]], dtype=np.float32)
        return Mao(pontos)

    def fechar(self):
        self._detector.close()
