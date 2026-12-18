"""One-off private credential handoff. Run only behind the owner's Cloud preview."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import argparse,json,os,re,secrets,time,urllib.parse,subprocess
root=Path(__file__).resolve().parents[1];private=root/'secrets';private.mkdir(mode=0o700,exist_ok=True)
parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=3000);parser.add_argument('--origin',required=True);args=parser.parse_args()
statefile=private/'setup-session.json'
if statefile.exists():key=json.loads(statefile.read_text())['key']
else:
 key=secrets.token_urlsafe(32);statefile.write_text(json.dumps({'key':key}));os.chmod(statefile,0o600)
base='/private-setup/'+key
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Настройка бота NovaSkill</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f6f8;color:#172738;font:15px/1.65 system-ui,sans-serif}main{max-width:620px;margin:50px auto;padding:0 24px}h1{font-size:30px;line-height:1.2;letter-spacing:-1px;margin:0 0 16px}h2{font-size:18px;margin:0 0 12px}.lead{color:#607080}.card{background:white;border:1px solid #dce1e6;border-radius:20px;padding:24px;margin-top:22px}label{display:block;font-weight:600;margin-bottom:8px}input,textarea{width:100%;border:1px solid #bdc9d6;border-radius:11px;padding:13px;font:inherit;color:inherit;min-width:0}textarea{resize:vertical;min-height:84px}button{border:0;border-radius:28px;background:#172738;color:white;padding:13px 20px;font:600 14px system-ui;cursor:pointer;margin-top:14px}button:disabled{opacity:.5;cursor:default}button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #315bfa;outline-offset:3px}.note{font-size:13px;color:#607080}.message{font-size:14px;color:#315bfa;min-height:24px;margin:10px 0 0}.badge{display:inline-block;background:#e6efdd;color:#3d5a30;padding:4px 10px;border-radius:20px;font-size:12px;margin-bottom:14px}.secondary{background:#e8ecf1;color:#172738}.hidden{display:none}</style><main><span class="badge">Закрытая настройка</span><h1>Подключим Telegram к таблице.</h1><p class="lead">Это страница настройки в вашем Cloud-окружении. Токен сохраняется в закрытом файле, а не в публичном сайте или GitHub.</p><section class="card"><h2>1. Токен от BotFather</h2><form id="token-form"><label for="token">Токен Telegram-бота</label><input id="token" type="password" autocomplete="off" placeholder="123456789:…" required><p class="note">Нужен токен бота с username, начинающимся на iloyou. Пароль и код входа в Telegram здесь не нужны.</p><button>Сохранить токен</button><p class="message" id="token-message" role="status"></p></form></section><section class="card"><h2>2. Вход в Google</h2><p class="note">Google запросит доступ для загрузки Apps Script и открытия доступа к таблице задания. Войдите в аккаунт, которому принадлежит таблица.</p><button id="google-login" class="secondary" disabled>Войти в Google</button><p class="note">После согласия Google перенаправит на localhost:8888. Если эта страница не откроется — скопируйте её полный адрес из адресной строки и вставьте ниже.</p><form id="callback-form"><label for="callback">Адрес после авторизации</label><textarea id="callback" autocomplete="off" placeholder="http://localhost:8888/?code=…" required></textarea><button>Завершить подключение Google</button><p class="message" id="google-message" role="status"></p></form></section><section class="card"><h2>3. Запуск скрипта</h2><p class="note">Когда токен сохранён и Google подключён, подготовьте скрипт. Первый запуск в Google требует вашего подтверждения.</p><button id="prepare">Подготовить скрипт</button><button id="open-script" class="secondary hidden">Открыть скрипт</button><p class="message" id="prepare-message" role="status"></p><button id="finish" class="secondary">Я запустил — проверить</button><p class="note">Если Google попросит включить Apps Script API, откройте <a href="https://script.google.com/home/usersettings" target="_blank" rel="noopener noreferrer">настройки Apps Script</a>, включите API и повторите подготовку.</p></section><p class="note">После сохранения я продолжу настройку и попрошу отправить один тестовый email боту.</p></main><script>
const base=location.pathname.endsWith('/')?location.pathname.slice(0,-1):location.pathname;let authUrl='',scriptUrl='';
async function post(route,body){const r=await fetch(base+route,{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':'SETUP_KEY'},body:JSON.stringify(body)});const d=await r.json();if(!r.ok)throw Error(d.message||'Не удалось сохранить');return d;}
document.querySelector('#token-form').onsubmit=async e=>{e.preventDefault();const m=document.querySelector('#token-message');try{await post('/token',{token:document.querySelector('#token').value});document.querySelector('#token').value='';m.textContent='Токен сохранён. Можно сообщить в чат «сохранён».'}catch(e){m.textContent=e.message}};
document.querySelector('#callback-form').onsubmit=async e=>{e.preventDefault();const m=document.querySelector('#google-message');try{await post('/google-callback',{url:document.querySelector('#callback').value});document.querySelector('#callback').value='';m.textContent='Адрес принят. Завершаю авторизацию…'}catch(e){m.textContent=e.message}};
document.querySelector('#google-login').onclick=async()=>{if(authUrl)window.open(authUrl,'_blank','noopener');else{try{await post('/google-start',{});document.querySelector('#google-message').textContent='Готовлю ссылку. Через несколько секунд нажмите «Войти в Google».'}catch(e){document.querySelector('#google-message').textContent=e.message}}};
document.querySelector('#prepare').onclick=async()=>{try{await post('/prepare',{});document.querySelector('#prepare-message').textContent='Подготавливаю скрипт…'}catch(e){document.querySelector('#prepare-message').textContent=e.message}};
document.querySelector('#finish').onclick=async()=>{try{await post('/finalize',{});document.querySelector('#prepare-message').textContent='Проверяю первый запуск…'}catch(e){document.querySelector('#prepare-message').textContent=e.message}};
document.querySelector('#open-script').onclick=()=>{if(scriptUrl)window.open(scriptUrl,'_blank','noopener')};
async function status(){try{const d=await(await fetch(base+'/status',{cache:'no-store'})).json();authUrl=d.authUrl||'';document.querySelector('#google-login').disabled=d.googleReady;document.querySelector('#google-login').textContent=d.googleReady?'Google подключён':authUrl?'Войти в Google':'Подготовить вход Google';if(d.tokenReady&&!document.querySelector('#token-message').textContent)document.querySelector('#token-message').textContent='Токен сохранён.';if(d.googleReady)document.querySelector('#google-message').textContent='Google подключён.';if(d.preparation){document.querySelector('#prepare-message').textContent=d.preparation.message;scriptUrl=d.preparation.url||'';document.querySelector('#open-script').classList.toggle('hidden',!scriptUrl);document.querySelector('#open-script').textContent=d.preparation.stage==='awaiting_email'?'Открыть бота':'Открыть скрипт'}}catch{}}status();setInterval(status,3000);
</script></html>'''.replace('SETUP_KEY',key)
def login_active():
 try:
  pid=int((private/'google-login.pid').read_text());command=(Path('/proc')/str(pid)/'cmdline').read_bytes()
  return b'scripts/google-login.py' in command and (Path('/proc')/str(pid)/'cwd').resolve()==root
 except (OSError,ValueError):return False
def write_private(name,value):
 p=private/name
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,'w') as f:f.write(value)
 os.chmod(p,0o600)
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root/'public'),**kw)
 def log_message(self,*a):pass
 def end_headers(self):
  self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');super().end_headers()
 def send_json(self,data,status=200):
  value=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(value)));self.end_headers();self.wfile.write(value)
 def do_GET(self):
  if self.path.rstrip('/')==base:
   data=page.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
  if self.path==base+'/status':
   auth=private/'google_login_url.txt';token=private/'telegram_token.txt'
   self.send_json({'tokenReady':token.exists() and bool(token.read_text().strip()),'googleReady':(private/'google-oauth.json').exists(),'preparation':json.loads((private/'preparation-state.json').read_text()) if (private/'preparation-state.json').exists() else None,'authUrl':auth.read_text().strip() if auth.exists() and login_active() else ''});return
  if self.path.startswith('/private-setup/') or self.path.startswith('/secrets') or '..' in urllib.parse.unquote(self.path):self.send_error(404);return
  super().do_GET()
 def do_POST(self):
  allowed={args.origin,'http://127.0.0.1:'+str(args.port),'http://localhost:'+str(args.port)}
  if self.headers.get('Origin') not in allowed or not secrets.compare_digest(self.headers.get('X-Setup-Key',''),key):self.send_json({'message':'Доступ запрещён'},403);return
  try:
   size=int(self.headers.get('Content-Length','0'))
   if size<1 or size>8192:raise ValueError('Некорректный размер запроса')
   data=json.loads(self.rfile.read(size))
   if self.path==base+'/google-start':
    if not login_active():
     with (private/'google-login.log').open('a') as log:
      subprocess.Popen(['python3',str(root/'scripts/google-login.py')],cwd=root,stdout=log,stderr=log,start_new_session=True)
   elif self.path in [base+'/prepare',base+'/finalize']:
    if not (private/'google-oauth.json').exists() or not (private/'telegram_token.txt').read_text().strip():raise ValueError('Сначала сохраните токен и подключите Google')
    with (private/'preparation.log').open('a') as log:
     subprocess.Popen(['python3',str(root/'scripts/deploy-apps-script.py')]+(['--finalize'] if self.path.endswith('/finalize') else []),cwd=root,stdout=log,stderr=log,start_new_session=True)
   elif self.path==base+'/token':
    value=str(data.get('token','')).strip()
    if not re.fullmatch(r'\d{5,16}:[A-Za-z0-9_-]{20,}',value):raise ValueError('Вставьте полный токен, выданный BotFather')
    write_private('telegram_token.txt',value)
   elif self.path==base+'/google-callback':
    value=str(data.get('url','')).strip();url=urllib.parse.urlparse(value)
    if url.hostname not in ['localhost','127.0.0.1'] or not urllib.parse.parse_qs(url.query).get('code'):raise ValueError('Нужен полный адрес localhost после входа в Google')
    if not login_active():raise ValueError('Вход Google устарел. Сначала нажмите «Подготовить вход Google».')
    expected=urllib.parse.parse_qs(urllib.parse.urlparse((private/'google_login_url.txt').read_text().strip()).query).get('state')
    if urllib.parse.parse_qs(url.query).get('state')!=expected:raise ValueError('Этот адрес относится к другому входу. Используйте последнюю ссылку Google.')
    write_private('google_callback.txt',value)
   else:self.send_json({'message':'Неизвестный адрес'},404);return
   self.send_json({'saved':True})
  except (ValueError,TypeError,json.JSONDecodeError) as error:self.send_json({'message':str(error)},400)
print('Private setup route: '+base,flush=True)
ThreadingHTTPServer(('0.0.0.0',args.port),Handler).serve_forever()
