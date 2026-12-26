import threading
import time
from collections import defaultdict, deque

DIA = 86400


class Limitador:
    def __init__(self, por_minuto, por_dia, global_por_dia, relogio=time.time):
        self.por_minuto = por_minuto
        self.por_dia = por_dia
        self.global_por_dia = global_por_dia
        self.relogio = relogio
        self._chamadas = defaultdict(deque)
        self._global = deque()
        self._trava = threading.Lock()

    def bloqueio(self, visitante):
        agora = self.relogio()
        with self._trava:
            fila = self._chamadas[visitante]
            for registro in (fila, self._global):
                while registro and agora - registro[0] > DIA:
                    registro.popleft()
            if len(self._global) >= self.global_por_dia:
                return "O limite de perguntas do site acabou por hoje."
            if len(fila) >= self.por_dia:
                return "Você chegou ao limite de perguntas de hoje."
            if sum(agora - momento <= 60 for momento in fila) >= self.por_minuto:
                return "Muitas perguntas seguidas. Espere um minuto."
            fila.append(agora)
            self._global.append(agora)
            return None
