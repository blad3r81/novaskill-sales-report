"""Google clasp OAuth handoff; authorization callback is read from an ignored file."""
from pathlib import Path
import json,os,pty,re,select,signal,subprocess,time,urllib.parse,fcntl
root=Path(__file__).resolve().parents[1]
private=root/'secrets';private.mkdir(mode=0o700,exist_ok=True)
loginlock=(private/'google-login.lock').open('w')
try:fcntl.flock(loginlock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Вход в Google уже запущен')
(private/'google-login.pid').write_text(str(os.getpid()))
login=private/'google-login';login.mkdir(mode=0o700,exist_ok=True)
# Only local manifest reading uses this marker. No API call uses it as a script ID.
(login/'.clasp.json').write_text(json.dumps({'scriptId':'local-authorization-only','rootDir':'.'}))
(login/'appsscript.json').write_text(json.dumps({'timeZone':'Etc/UTC','runtimeVersion':'V8','oauthScopes':['https://www.googleapis.com/auth/script.projects','https://www.googleapis.com/auth/drive']}))
callback=private/'google_callback.txt';callback.touch(mode=0o600,exist_ok=True);os.chmod(callback,0o600)
if callback.read_text().strip():raise SystemExit('Файл google_callback.txt уже содержит данные. Не запускайте повторный вход поверх существующего.')
master,slave=pty.openpty()
child=subprocess.Popen(['npm','exec','--yes','--package=@google/clasp@3.4.1','--','clasp','-A',str(private/'google-oauth.json'),'login','--no-localhost','--use-project-scopes'],cwd=login,stdin=slave,stdout=slave,stderr=slave,start_new_session=True)
os.close(slave);buffer='';announced=False;fed=False;deadline=time.monotonic()+60*60
try:
 while child.poll() is None and time.monotonic()<deadline:
  ready,_,_=select.select([master],[],[],.25)
  if ready:
   try:chunk=os.read(master,65536).decode(errors='replace')
   except OSError:break
   if not fed:
    buffer=(buffer+chunk)[-30000:]
    urls=re.findall(r'https://accounts\.google\.com/[^\s\x1b]+',buffer)
    if urls and not announced:
     (private/'google_login_url.txt').write_text(urls[-1]+'\n')
     print('GOOGLE_AUTH_URL='+urls[-1],flush=True)
     print('После входа сохраните полный localhost callback URL в secrets/google_callback.txt.',flush=True)
     announced=True
  if announced and not fed:
   value=callback.read_text().strip()
   if value:
    parsed=urllib.parse.urlparse(value)
    if parsed.hostname not in ['localhost','127.0.0.1'] or not urllib.parse.parse_qs(parsed.query).get('code'):
     raise ValueError('Нужен полный адрес localhost с code после авторизации Google')
    # Never echo callback codes into terminal or tool output.
    os.write(master,(value+'\r').encode());fed=True
 if child.poll() is None:child.terminate()
 result=child.wait(timeout=10)
 auth=private/'google-oauth.json'
 if result==0 and auth.exists():
  os.chmod(auth,0o600);callback.write_text('');print('GOOGLE_AUTH_COMPLETE',flush=True)
 else:
  print('Вход не завершён. Если Google показал ошибку, сообщите только её текст, без кода авторизации.',flush=True)
  raise SystemExit(1)
finally:
 if child.poll() is None:os.killpg(child.pid,signal.SIGTERM)
 os.close(master)
 pidfile=private/'google-login.pid'
 if pidfile.exists() and pidfile.read_text().strip()==str(os.getpid()):pidfile.unlink()
