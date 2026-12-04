"""Guardia v2 (propuesta E052b): agrega a la guardia por cliente (guardia.py) tres defensas contra el ataque DISTRIBUIDO:
1) límite global para tráfico anónimo (cubo de fichas único: no importa cuántas identidades use el atacante),
2) carril reservado: una plaza de concurrencia solo para usuarios autenticados (sesión o token),
3) alerta de ataque distribuido cuando los rechazos globales superan un umbral en una ventana.
No sustituye un WAF/CDN: protege el motor cuando el tráfico ya llegó al servidor."""
import time, threading
from guardia import Guardia, MAX_CHARS
class GuardiaV2(Guardia):
    def __init__(self, capacidad=5, recarga=0.5, plazas_anonimas=3, plazas_reservadas=1, rafaga_global=10, recarga_global=4.0, umbral_alerta=50, ventana_s=10):
        super().__init__(capacidad, recarga, plazas_anonimas)
        self.sem_res = threading.BoundedSemaphore(plazas_reservadas)
        self.g_cap, self.g_rec, self.g_fichas, self.g_t = rafaga_global, recarga_global, rafaga_global, time.time()
        self.umbral, self.ventana, self.rech_globales, self.ultima_alerta = umbral_alerta, ventana_s, [], 0
        self.local = threading.local()
    def _alerta(self, ahora):
        self.rech_globales = [t for t in self.rech_globales if ahora - t < self.ventana] + [ahora]
        if len(self.rech_globales) >= self.umbral and ahora - self.ultima_alerta > 60:
            self.ultima_alerta = ahora; self._log('global', 'ALERTA_ataque_distribuido', rechazos=len(self.rech_globales))
    def admitir(self, cliente, texto, autenticado=False):
        if len(texto) > MAX_CHARS: self._log(cliente, 'rechazo_longitud', n=len(texto)); return 413
        with self.lock:
            ahora = time.time()
            if not autenticado:
                self.g_fichas = min(self.g_cap, self.g_fichas + (ahora - self.g_t) * self.g_rec); self.g_t = ahora
                if self.g_fichas < 1: self._log(cliente, 'rechazo_global'); self._alerta(ahora); return 429
                self.g_fichas -= 1
            fichas, ult = self.cubetas.get(cliente, (self.cap, ahora)); fichas = min(self.cap, fichas + (ahora - ult) * self.rec)
            if fichas < 1: self.cubetas[cliente] = (fichas, ahora); self._log(cliente, 'rechazo_tasa'); return 429
            self.cubetas[cliente] = (fichas - 1, ahora)
        elegida = None
        if autenticado and self.sem_res.acquire(blocking=False): elegida = self.sem_res
        elif self.sem.acquire(blocking=False): elegida = self.sem
        if elegida is None: self._log(cliente, 'rechazo_saturacion'); return 503
        self.local.sem = elegida; return 200
    def liberar(self):
        s = getattr(self.local, 'sem', None)
        if s is not None: s.release(); self.local.sem = None
