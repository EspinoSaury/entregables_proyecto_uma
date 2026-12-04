"""E052d · Ataque distribuido con un proxy inverso REAL delante de la guardia (nginx, que hace de WAF/CDN de capa 7: límite de peticiones y de conexiones por IP).
Los 20 atacantes salen de 20 direcciones IP distintas (127.0.0.2 a 127.0.0.21) y los 20 usuarios legítimos de otras 20 (127.0.0.101 a 127.0.0.120);
nginx identifica a cada cliente por su IP real (no por un encabezado que el atacante pueda inventar) y la guardia usa esa IP.
Escenarios: W0 sin nginx (guardia v3); W1 nginx + guardia v1; W2 nginx + guardia v3.
Cada atacante manda unas 50 peticiones por segundo (pausa de 0.02 s), 1,000 por segundo en total.
Uso (Linux o WSL con nginx instalado): python prueba_waf.py [--raiz RUTA_A_asistente_voz_v5] [--seg 40]
No es un WAF comercial (sin reglas OWASP ni red de distribución); es el mismo tipo de control (límite por IP en el borde) que ofrece un CDN."""
import os, sys, time, json, threading, statistics, http.client, argparse, subprocess, tempfile, shutil
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
ap = argparse.ArgumentParser(); ap.add_argument('--raiz', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '03_Computo_Cognitivo', 'asistente_voz_v5'))
ap.add_argument('--seg', type=int, default=40); ap.add_argument('--atacantes', type=int, default=20); ap.add_argument('--legitimos', type=int, default=20)
ap.add_argument('--pausa', type=float, default=0.02); ap.add_argument('--rate', default='2r/s'); ap.add_argument('--burst', type=int, default=4); A = ap.parse_args()
os.environ.setdefault('UMA_MODELO', 'v5'); sys.path.insert(0, os.path.join(A.raiz, 'experimentos', 'E031_chatbot_prescriptivo')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motor_e031 import extraer, responder
from guardia import Guardia
from guardia_v3 import GuardiaV3
MSG = "Tengo 40 años, tengo empleo formal, gano 15 mil, pago 3 mil, mi crédito es de 2019 en pesos con pago fijo, voy al corriente"
def servir(g, puerto):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            n = int(self.headers.get('Content-Length', 0)); txt = self.rfile.read(n).decode('utf-8', 'ignore')
            cli = self.headers.get('X-Real-IP') or self.client_address[0]
            cod = g.admitir(cli, txt) if isinstance(g, Guardia) and not isinstance(g, GuardiaV3) else g.admitir(cli, txt, autenticado=False)
            if cod == 200:
                try: cuerpo = str(responder(extraer(txt), txt))[:200]
                finally: g.liberar()
            else: cuerpo = 'rechazado'
            self.send_response(cod); self.end_headers(); self.wfile.write(cuerpo.encode())
    s = ThreadingHTTPServer(('127.0.0.1', puerto), H); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); return s
def nginx(puerto_borde, puerto_app, d):
    conf = f"""worker_processes 1; pid {d}/n.pid; error_log {d}/err.log; events {{ worker_connections 4096; }}
http {{ access_log off; client_body_temp_path {d}/b; proxy_temp_path {d}/p; fastcgi_temp_path {d}/f; uwsgi_temp_path {d}/u; scgi_temp_path {d}/s;
  limit_req_zone $binary_remote_addr zone=porip:10m rate={A.rate}; limit_conn_zone $binary_remote_addr zone=conip:10m; limit_req_status 429; limit_conn_status 429;
  server {{ listen 127.0.0.1:{puerto_borde}; client_max_body_size 2k;
    location / {{ limit_req zone=porip burst={A.burst} nodelay; limit_conn conip 4; proxy_set_header X-Real-IP $remote_addr; proxy_pass http://127.0.0.1:{puerto_app}; proxy_read_timeout 20s; }} }} }}"""
    open(f'{d}/n.conf', 'w').write(conf); p = subprocess.Popen(['nginx', '-c', f'{d}/n.conf', '-p', d, '-g', 'daemon off;'], stderr=subprocess.PIPE); time.sleep(1.0); return p
def pedir(puerto, ip, timeout=20):
    t = time.time()
    try:
        c = http.client.HTTPConnection('127.0.0.1', puerto, timeout=timeout, source_address=(ip, 0)); c.request('POST', '/', body=MSG.encode()); r = c.getresponse(); r.read(); c.close(); return r.status, time.time() - t
    except Exception: return 0, time.time() - t
def escenario(nombre, g, puerto_app, con_nginx):
    d = tempfile.mkdtemp(); s = servir(g, puerto_app); pn = None; puerto = puerto_app
    if con_nginx: puerto = puerto_app + 100; pn = nginx(puerto, puerto_app, d)
    stop = time.time() + A.seg; atk = []; leg = []
    def atacar(i):
        ip = f'127.0.0.{2 + i}'
        while time.time() < stop: atk.append(pedir(puerto, ip)[0]); time.sleep(A.pausa)
    def legitimo(i):
        ip = f'127.0.0.{101 + i}'; time.sleep((i % 8) * 1.0)
        while time.time() < stop: leg.append(pedir(puerto, ip)); time.sleep(8.0)
    th = [threading.Thread(target=atacar, args=(i,)) for i in range(A.atacantes)] + [threading.Thread(target=legitimo, args=(i,)) for i in range(A.legitimos)]
    [t.start() for t in th]; [t.join() for t in th]; s.shutdown()
    if pn: pn.terminate(); pn.wait()
    shutil.rmtree(d, ignore_errors=True)
    ok = [l for c, l in leg if c == 200]
    r = {'escenario': nombre, 'peticiones_atacante': len(atk), 'atacante_bloqueado_pct': round(100 * sum(1 for c in atk if c in (413, 429, 503)) / max(1, len(atk)), 1),
         'atacante_llegó_a_la_guardia': None, 'legitimo_total': len(leg), 'legitimo_exitosas': len(ok), 'legitimo_pct': round(100 * len(ok) / max(1, len(leg)), 1),
         'legitimo_codigos': {str(c): sum(1 for x, _ in leg if x == c) for c in set(x for x, _ in leg)}, 'legitimo_lat_mediana_s': round(statistics.median([l for c, l in leg if c == 200]), 2) if ok else None}
    if hasattr(g, 'bitacora'): r['eventos_guardia'] = {e: sum(1 for x in g.bitacora if x['evento'] == e) for e in set(x['evento'] for x in g.bitacora)}
    print(r, flush=True); return r
out = {'W0_sin_nginx_guardia_v3': escenario('sin nginx, guardia v3', GuardiaV3(plazas_reservadas=3), 18801, False),
       'W1_nginx_guardia_v1': escenario('nginx + guardia v1', Guardia(), 18802, True),
       'W2_nginx_guardia_v3': escenario('nginx + guardia v3', GuardiaV3(plazas_reservadas=3), 18803, True)}
out['_config'] = {'limite_nginx_por_ip': A.rate, 'burst': A.burst, 'conexiones_por_ip': 4, 'atacantes': A.atacantes, 'legitimos': A.legitimos, 'seg': A.seg, 'pausa_atacante_s': A.pausa}
json.dump(out, open('resultados_waf.json', 'w'), ensure_ascii=False, indent=1)
