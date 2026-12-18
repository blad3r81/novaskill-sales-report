"""Prepare private Apps Script upload files. Never print or track the bot token."""
from pathlib import Path
import json,os,urllib.request,urllib.error
root=Path(__file__).resolve().parents[1]
token_file=root/'secrets/telegram_token.txt'
if not token_file.exists() or not token_file.read_text().strip():raise SystemExit('Сначала сохраните токен в secrets/telegram_token.txt')
token=token_file.read_text().strip();os.chmod(token_file,0o600)
if any(c.isspace() for c in token) or ':' not in token:raise SystemExit('В файле должен быть только токен BotFather, без пояснений')
try:
 request=urllib.request.Request('https://api.telegram.org/bot'+token+'/getMe',data=b'{}',headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(request,timeout=20) as response:data=json.load(response)
except urllib.error.HTTPError as error:raise SystemExit('Telegram отклонил проверку токена, HTTP '+str(error.code)) from None
except Exception:raise SystemExit('Не удалось связаться с Telegram; токен не выводится') from None
if not data.get('ok'):raise SystemExit('Telegram не подтвердил токен')
username=data['result'].get('username','')
if not username.lower().startswith('iloyou'):raise SystemExit('Для ТЗ username бота должен начинаться с iloyou')
out=root/'secrets/apps-script';out.mkdir(mode=0o700,parents=True,exist_ok=True)
(out/'Code.gs').write_text((root/'bot/Code.gs').read_text())
manifest={'timeZone':'Etc/UTC','runtimeVersion':'V8','exceptionLogging':'STACKDRIVER','oauthScopes':['https://www.googleapis.com/auth/spreadsheets','https://www.googleapis.com/auth/script.external_request','https://www.googleapis.com/auth/script.scriptapp']}
(out/'appsscript.json').write_text(json.dumps(manifest,indent=2)+'\n')
bootstrap='''/** Private one-time initialization; remove this file after successful setup. */
function initializeBot() {
  PropertiesService.getScriptProperties().setProperty('BOT_TOKEN', TOKEN_VALUE);
  setup();
  const username = telegram('getMe').username;
  SpreadsheetApp.openById(SUBMISSION_ID).getSheetByName('Задание №1').getRange('B11').setValue('Бот включён: https://t.me/' + username + '. Живая проверка записи email ещё ожидается.');
  SpreadsheetApp.flush();
}
'''.replace('TOKEN_VALUE',json.dumps(token))
(out/'InitializePrivate.gs').write_text(bootstrap)
for name in ['Code.gs','appsscript.json','InitializePrivate.gs']:os.chmod(out/name,0o600)
(root/'secrets/bot-identity.json').write_text(json.dumps({'username':username,'url':'https://t.me/'+username},indent=2)+'\n')
print('Telegram подтвердил бота: @'+username)
print('Приватные файлы подготовлены в secrets/apps-script. Они исключены из Git.')
