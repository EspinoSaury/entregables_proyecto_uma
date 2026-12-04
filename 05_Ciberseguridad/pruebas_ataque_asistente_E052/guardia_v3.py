"""Guardia v3 (E052c): corrige el pendiente de la v2, donde el usuario anónimo legítimo no se atendía bajo ataque distribuido (0 de 6).
Idea: además del cubo global compartido (tráfico anónimo), hay un cubo de RESERVA que solo pueden usar los clientes de BAJO VOLUMEN
(a lo más `max_bajo` peticiones propias en los últimos `ventana_vol` segundos). Un atacante que repite peticiones sube su volumen y pierde acceso
a la reserva (de fichas y de una plaza de concurrencia reservada); una persona que escribe un mensaje cada tanto la conserva.
Límite conocido: un atacante con MUCHAS identidades que manda pocas peticiones cada una también usa la reserva (se agota en ráfagas de identidades
nuevas). Contra eso hacen falta un WAF/CDN, un desafío (CAPTCHA) o autenticación; esta guardia solo protege el motor."""
import time
from collections import deque
from guardia_v2 import GuardiaV2
from guardia import MAX_CHARS
class GuardiaV3(GuardiaV2):
    def __init__(self, *a, reserva_cap=6, reserva_rec=2.0, max_bajo=3, ventana_vol=10, **k):
        super().__init__(*a, **k)
        self.r_cap, self.r_rec, self.r_fichas, self.r_t = reserva_cap, reserva_rec, reserva_cap, time.time()
        self.max_bajo, self.ventana_vol, self.hist = max_bajo, ventana_vol, {}
    def admitir(self, cliente, texto, autenticado=False):
        if len(texto) > MAX_CHARS: self._log(cliente, 'rechazo_longitud', n=len(texto)); return 413
        with self.lock:
            ahora = time.time()
            h = self.hist.setdefault(cliente, deque()); h.append(ahora)
            while h and ahora - h[0] > self.ventana_vol: h.popleft()
            while len(h) > 50: h.popleft()          # acota memoria de quien repite sin parar
            bajo = len(h) <= self.max_bajo; usa_reserva = False
            if not autenticado:
                self.g_fichas = min(self.g_cap, self.g_fichas + (ahora - self.g_t) * self.g_rec); self.g_t = ahora
                self.r_fichas = min(self.r_cap, self.r_fichas + (ahora - self.r_t) * self.r_rec); self.r_t = ahora
                if self.g_fichas >= 1: self.g_fichas -= 1
                elif bajo and self.r_fichas >= 1: self.r_fichas -= 1; usa_reserva = True
                else: self._log(cliente, 'rechazo_global'); self._alerta(ahora); return 429
            fichas, ult = self.cubetas.get(cliente, (self.cap, ahora)); fichas = min(self.cap, fichas + (ahora - ult) * self.rec)
            if fichas < 1: self.cubetas[cliente] = (fichas, ahora); self._log(cliente, 'rechazo_tasa'); return 429
            self.cubetas[cliente] = (fichas - 1, ahora)
        elegida = None
        if (autenticado or usa_reserva) and self.sem_res.acquire(blocking=False): elegida = self.sem_res
        elif self.sem.acquire(blocking=False): elegida = self.sem
        if elegida is None: self._log(cliente, 'rechazo_saturacion'); return 503
        self.local.sem = elegida; return 200
