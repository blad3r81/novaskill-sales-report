"""Deploy the private bot script using the owner's explicit Google OAuth grant."""
from pathlib import Path
import argparse,csv,fcntl,io,json,os,subprocess,time,urllib.request,urllib.parse,urllib.error
root=Path(__file__).resolve().parents[1];private=root/'secrets';sheet='1LlYd8kYcgHMgCbAFNlN8YEau-6Ct-47MjqZ0eM0WVGc'
parser=argparse.ArgumentParser();parser.add_argument('--finalize',action='store_true');args=parser.parse_args()
lock=(private/'deployment.lock').open('w')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Подготовка уже выполняется')
def save(name,data):
 p=private/name;p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');os.chmod(p,0o600)
def status(stage,message,url=None):save('preparation-state.json',{'stage':stage,'message':message,**({'url':url} if url else {})})
class APIError(Exception):
 def __init__(self,code,message):self.code=code;super().__init__(message)
try:
 store=json.loads((private/'google-oauth.json').read_text());credential=store.get('tokens',{}).get('default',{})
 if not credential.get('access_token'):raise ValueError('Сначала завершите вход в Google')
 def refresh():
  body=urllib.parse.urlencode({k:credential[k] for k in ['client_id','client_secret','refresh_token']}|{'grant_type':'refresh_token'}).encode()
  with urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token',data=body),timeout=30) as r:value=json.load(r)
  credential['access_token']=value['access_token'];save('google-oauth.json',store)
 def api(method,url,body=None,raw=False,retry=True):
  req=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,method=method,headers={'Authorization':'Bearer '+credential['access_token'],'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=30) as response:
    data=response.read();return data if raw else json.loads(data) if data else {}
  except urllib.error.HTTPError as error:
   data=error.read().decode(errors='replace')
   if error.code==401 and retry:refresh();return api(method,url,body,raw,retry=False)
   if error.code==403 and ('Apps Script API' in data or 'script.google.com/home/usersettings' in data):raise APIError(403,'В Google нужно включить Apps Script API на странице настроек, затем повторить подготовку.') from None
   raise APIError(error.code,'Google API отклонил действие (HTTP '+str(error.code)+'). Проверьте аккаунт и выданные разрешения.') from None
 file=api('GET','https://www.googleapis.com/drive/v3/files/'+sheet+'?fields=id,capabilities(canShare)')
 if file.get('id')!=sheet or not file.get('capabilities',{}).get('canShare'):raise ValueError('Войдите в Google-аккаунт владельца таблицы задания')
 projectfile=private/'script-project.json';project=json.loads(projectfile.read_text()) if projectfile.exists() else {}
 if not args.finalize:
  status('preparing','Проверяю бота и загружаю скрипт в Google…')
  result=subprocess.run(['python3',str(root/'scripts/prepare-apps-script.py')],capture_output=True,text=True,cwd=root)
  if result.returncode:raise ValueError(result.stderr.strip().splitlines()[-1] if result.stderr.strip() else 'Проверьте токен Telegram-бота')
  if not project.get('scriptId'):
   if project.get('creationPending'):raise ValueError('Создание проекта ранее прервалось. Не создавайте дубликат: сообщите об этом в чат.')
   save('script-project.json',{'creationPending':True})
   try:created=api('POST','https://script.googleapis.com/v1/projects',{'title':'NovaSkill — Telegram email bot','parentId':sheet})
   except APIError:save('script-project.json',{});raise
   project={'scriptId':created['scriptId']};save('script-project.json',project)
  folder=private/'apps-script'
  files=[{'name':'appsscript','type':'JSON','source':(folder/'appsscript.json').read_text()}]+[{'name':name,'type':'SERVER_JS','source':(folder/(name+'.gs')).read_text()} for name in ['Code','InitializePrivate']]
  api('PUT','https://script.googleapis.com/v1/projects/'+project['scriptId']+'/content',{'files':files})
  url='https://script.google.com/d/'+project['scriptId']+'/edit'
  status('awaiting_setup','Скрипт загружен. Откройте редактор, выберите initializeBot и нажмите «Выполнить». Подтвердите доступ Google.',url)
  print('Apps Script подготовлен; ожидается первый запуск владельцем.')
 else:
  if not project.get('scriptId'):raise ValueError('Сначала подготовьте скрипт')
  identity=json.loads((private/'bot-identity.json').read_text())
  raw=api('GET','https://www.googleapis.com/drive/v3/files/'+sheet+'/export?mimeType=text%2Fcsv',raw=True)
  rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
  if len(rows)<11 or len(rows[10])<2 or not rows[10][1].startswith('Бот включён: '+identity['url']):raise ValueError('Первый запуск initializeBot ещё не подтверждён в таблице')
  clean=[{'name':'appsscript','type':'JSON','source':(private/'apps-script/appsscript.json').read_text()},{'name':'Code','type':'SERVER_JS','source':(root/'bot/Code.gs').read_text()}]
  token=(private/'telegram_token.txt').read_text().strip()
  assert all(token not in f['source'] for f in clean)
  api('PUT','https://script.googleapis.com/v1/projects/'+project['scriptId']+'/content',{'files':clean})
  remote=api('GET','https://script.googleapis.com/v1/projects/'+project['scriptId']+'/content')
  if any(f['name']=='InitializePrivate' or token in f.get('source','') for f in remote.get('files',[])):raise ValueError('Приватный установочный файл пока не удалён из Google')
  permissions=api('GET','https://www.googleapis.com/drive/v3/files/'+sheet+'/permissions?fields=permissions(id,type,role)')
  if not any(p.get('type')=='anyone' and p.get('role')=='reader' for p in permissions.get('permissions',[])):
   api('POST','https://www.googleapis.com/drive/v3/files/'+sheet+'/permissions?sendNotificationEmail=false',{'type':'anyone','role':'reader','allowFileDiscovery':False})
  local=private/'apps-script/InitializePrivate.gs'
  if local.exists():local.unlink()
  status('awaiting_email','Бот включён, таблица открыта по ссылке. Отправьте один тестовый email боту в Telegram.',identity['url'])
  print('Бот включён; ожидается живая проверка входящего email.')
except (APIError,ValueError,KeyError,FileNotFoundError) as error:
 message=str(error)
 if 'ya29.' in message or '/bot' in message:message='Не удалось завершить настройку. Сообщите в чат; секреты не выводятся.'
 status('error',message);raise SystemExit(message)
except Exception:
 status('error','Настройка прервалась. Сообщите в чат, чтобы проверить состояние без повторного создания проекта.')
 raise SystemExit('Настройка прервалась; секреты не выводятся') from None
