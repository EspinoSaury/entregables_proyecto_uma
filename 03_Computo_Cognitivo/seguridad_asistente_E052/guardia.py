"""Guardia del chatbot (mitigación de los puntos de fuga y del abuso): longitud máxima, tasa por cliente,
concurrencia máxima y bitácora. Se usa antes de llamar a extraer()/responder()."""
import time, threading, json, re
MAX_CHARS = 1000
class Guardia:
    def __init__(self, capacidad=5, recarga=0.5, max_concurrentes=4, bitacora=None):
        self.cap, self.rec, self.sem = capacidad, recarga, threading.BoundedSemaphore(max_concurrentes)
        self.cubetas, self.lock, self.bitacora = {}, threading.Lock(), bitacora if bitacora is not None else []
    def _log(self, cliente, evento, **kw): self.bitacora.append({'t': round(time.time(), 3), 'cliente': cliente, 'evento': evento, **kw})
    def admitir(self, cliente, texto):
        if len(texto) > MAX_CHARS: self._log(cliente, 'rechazo_longitud', n=len(texto)); return 413
        with self.lock:
            ahora = time.time(); fichas, ult = self.cubetas.get(cliente, (self.cap, ahora))
            fichas = min(self.cap, fichas + (ahora - ult) * self.rec)
            if fichas < 1: self.cubetas[cliente] = (fichas, ahora); self._log(cliente, 'rechazo_tasa'); return 429
            self.cubetas[cliente] = (fichas - 1, ahora)
        if not self.sem.acquire(blocking=False): self._log(cliente, 'rechazo_saturacion'); return 503
        return 200
    def liberar(self): self.sem.release()
