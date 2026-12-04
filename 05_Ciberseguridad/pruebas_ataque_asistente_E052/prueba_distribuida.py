"""E052b · Prueba del ataque DISTRIBUIDO contra la guardia v2 (la guardia v1 falló con 20 identidades: 0 de 13 legítimos).
Uso (PowerShell, en esta carpeta):  python prueba_distribuida.py [--raiz RUTA_A_asistente_voz_v5] [--seg 15] [--atacantes 20]
Escenarios: D) guardia v1; E) v2 con legítimos anónimos; F) v2 con legítimos autenticados; G) v3 con legítimos anónimos; H) v3 con legítimos autenticados. Por defecto 20 atacantes (identidades distintas) y 20 usuarios legítimos que mandan un mensaje cada 8 s (lo que tarda una persona en escribir; en total unas 2.5 peticiones por segundo).
Resultado: resultados_distribuido.json. Se corre contra un servidor local con datos sintéticos."""
import os, sys, time, json, threading, statistics, http.client, argparse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
ap = argparse.ArgumentParser(); ap.add_argument('--raiz', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '03_Computo_Cognitivo', 'asistente_voz_v5'))
ap.add_argument('--seg', type=int, default=15); ap.add_argument('--atacantes', type=int, default=20); ap.add_argument('--legitimos', type=int, default=20); ap.add_argument('--solo', default='DEFGH'); A = ap.parse_args()
os.environ.setdefault('UMA_MODELO', 'v5'); sys.path.insert(0, os.path.join(A.raiz, 'experimentos', 'E031_chatbot_prescriptivo')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motor_e031 import extraer, responder
from guardia import Guardia
from guardia_v2 import GuardiaV2
from guardia_v3 import GuardiaV3
MSG = "Tengo 40 años, tengo empleo formal, gano 15 mil, pago 3 mil, mi crédito es de 2019 en pesos con pago fijo, voy al corriente"
def servir(g, puerto):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            n = int(self.headers.get('Content-Length', 0)); txt = self.rfile.read(n).decode('utf-8', 'ignore'); cli = self.headers.get('X-Cliente', 'x'); auth = self.headers.get('X-Auth') == '1'
            cod = g.admitir(cli, txt, autenticado=auth) if isinstance(g, GuardiaV2) else g.admitir(cli, txt)
            if cod == 200:
                try: cuerpo = str(responder(extraer(txt), txt))[:200]
                finally: g.liberar()
            else: cuerpo = 'rechazado'
            self.send_response(cod); self.end_headers(); self.wfile.write(cuerpo.encode())
    s = ThreadingHTTPServer(('127.0.0.1', puerto), H); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); return s
def pedir(puerto, cli, auth, timeout=10):
    t = time.time()
    try:
        c = http.client.HTTPConnection('127.0.0.1', puerto, timeout=timeout); c.request('POST', '/', body=MSG.encode(), headers={'X-Cliente': cli, 'X-Auth': '1' if auth else '0'}); r = c.getresponse(); r.read(); c.close(); return r.status, time.time() - t
    except Exception: return 0, time.time() - t
def escenario(nombre, g, puerto, legit_auth):
    s = servir(g, puerto); stop = time.time() + A.seg; atk = []; leg = []
    def atacar(i):
        while time.time() < stop: atk.append(pedir(puerto, f'atacante{i}', False, 20)[0])
    def legitimo(i):
        time.sleep((i % 8) * 1.0)
        while time.time() < stop: leg.append(pedir(puerto, f'persona_legitima{i}', legit_auth)); time.sleep(8.0)
    th = [threading.Thread(target=atacar, args=(i,)) for i in range(A.atacantes)] + [threading.Thread(target=legitimo, args=(i,)) for i in range(A.legitimos)]
    [t.start() for t in th]; [t.join() for t in th]; s.shutdown()
    ok = [l for c, l in leg if c == 200]
    r = {'escenario': nombre, 'peticiones_atacante': len(atk), 'rechazadas_atacante': sum(1 for c in atk if c in (413, 429, 503)), 'legitimo_total': len(leg), 'legitimo_exitosas': len(ok),
         'legitimo_lat_mediana_s': round(statistics.median([l for _, l in leg]), 2) if leg else None}
    if hasattr(g, 'bitacora'): r['eventos'] = {e: sum(1 for x in g.bitacora if x['evento'] == e) for e in set(x['evento'] for x in g.bitacora)}
    print(r, flush=True); return r
out = {k: v for k, v in {'D_guardia_v1_20_identidades': lambda: escenario('guardia v1, legítimo anónimo', Guardia(), 18711, False),
       'E_guardia_v2_legitimo_anonimo': lambda: escenario('guardia v2, legítimo anónimo', GuardiaV2(), 18712, False),
       'F_guardia_v2_legitimo_autenticado': lambda: escenario('guardia v2, legítimo autenticado', GuardiaV2(), 18713, True),
       'G_guardia_v3_legitimo_anonimo': lambda: escenario('guardia v3, legítimo anónimo', GuardiaV3(plazas_reservadas=3), 18714, False),
       'H_guardia_v3_legitimo_autenticado': lambda: escenario('guardia v3, legítimo autenticado', GuardiaV3(plazas_reservadas=3), 18715, True)}.items() if k[0] in A.solo}
out = {k: f() for k, f in out.items()}
json.dump(out, open('resultados_distribuido.json', 'w'), ensure_ascii=False, indent=1)
