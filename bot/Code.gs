/** Bind to the submission Google Sheet. Store BOT_TOKEN in Script Properties, not here. */
const SUBMISSION_ID = "1LlYd8kYcgHMgCbAFNlN8YEau-6Ct-47MjqZ0eM0WVGc";
function extractEmail(text) {
  const value = String(text || "").trim();
  // One complete address per message; +tags, subdomains and common punctuation supported.
  if (
    value.length > 254 ||
    !/^[a-zA-Z0-9.!#$%&'*+\/= ?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)+$/.test(
      value,
    ) ||
    /\s/.test(value)
  )
    return null;
  const local = value.split("@")[0];
  if (
    local.length > 64 ||
    local.startsWith(".") ||
    local.endsWith(".") ||
    local.includes("..")
  )
    return null;
  return value;
}
function telegram(method, body) {
  const token =
    PropertiesService.getScriptProperties().getProperty("BOT_TOKEN");
  if (!token) throw new Error("В Script Properties отсутствует BOT_TOKEN");
  const response = UrlFetchApp.fetch(
    "https://api.telegram.org/bot" + token + "/" + method,
    {
      method: "post",
      contentType: "application/json",
      payload: JSON.stringify(body || {}),
      muteHttpExceptions: true,
    },
  );
  let data;
  try {
    data = JSON.parse(response.getContentText());
  } catch (_) {
    throw new Error("Telegram вернул некорректный ответ");
  }
  if (!data.ok)
    throw new Error("Ошибка Telegram API: HTTP " + response.getResponseCode());
  return data.result;
}
function setup() {
  const identity = telegram("getMe");
  if (!/^iloyou[a-z0-9_]+$/i.test(identity.username || ""))
    throw new Error("По ТЗ username бота должен начинаться с iloyou");
  if (telegram("getWebhookInfo").url)
    throw new Error(
      "У бота установлен webhook. Используйте отдельного бота для этого задания.",
    );
  const book = SpreadsheetApp.openById(SUBMISSION_ID);
  if (!book.getSheetByName("Задача 2"))
    throw new Error("В таблице не найден лист «Задача 2»");
  if (
    !ScriptApp.getProjectTriggers().some(
      (t) => t.getHandlerFunction() === "pollTelegram",
    )
  ) {
    ScriptApp.newTrigger("pollTelegram").timeBased().everyMinutes(1).create();
  }
  pollTelegram();
}
function pollTelegram() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const props = PropertiesService.getScriptProperties();
    const offset = Number(props.getProperty("TELEGRAM_OFFSET") || 0);
    const updates = telegram("getUpdates", {
      offset,
      limit: 100,
      timeout: 0,
      allowed_updates: ["message"],
    });
    const sheet =
      SpreadsheetApp.openById(SUBMISSION_ID).getSheetByName("Задача 2");
    if (!sheet) throw new Error("Не найден лист «Задача 2»");
    for (const update of updates) {
      const message = update.message;
      if (
        message &&
        message.chat.type === "private" &&
        typeof message.text === "string"
      ) {
        const address = extractEmail(message.text);
        if (address) {
          const last = sheet.getLastRow();
          const duplicate =
            last > 1 &&
            sheet
              .getRange(2, 3, last - 1, 1)
              .getValues()
              .some((r) => String(r[0]) === String(update.update_id));
          if (!duplicate) {
            // Prefix forces a literal cell value, including addresses beginning with = or +.
            sheet
              .getRange(last + 1, 1, 1, 3)
              .setValues([
                ["'" + address, new Date().toISOString(), update.update_id],
              ]);
            SpreadsheetApp.flush();
          }
          telegram("sendMessage", {
            chat_id: message.chat.id,
            text: "Email сохранён в таблицу: " + address,
          });
        } else {
          telegram("sendMessage", {
            chat_id: message.chat.id,
            text: "Пришлите один email отдельным сообщением, например name@example.com. Адрес будет записан в Google Таблицу тестового задания.",
          });
        }
      }
      // Advance only after successful processing. A retry checks the durable update ID.
      props.setProperty("TELEGRAM_OFFSET", String(update.update_id + 1));
    }
  } finally {
    lock.releaseLock();
  }
}
function stopBot() {
  ScriptApp.getProjectTriggers()
    .filter((t) => t.getHandlerFunction() === "pollTelegram")
    .forEach((t) => ScriptApp.deleteTrigger(t));
}
