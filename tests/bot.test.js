import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
const source = readFileSync(new URL("../bot/Code.gs", import.meta.url), "utf8");
const context = vm.createContext({});
vm.runInContext(source, context);
test("bot accepts complete common addresses and plus tags without altering them", () => {
  for (const email of [
    "name@example.com",
    "First.Last+course@sub.example.co.uk",
    "=tag@example.com",
    "USER@EXAMPLE.COM",
  ])
    assert.equal(context.extractEmail(email), email);
});
test("bot rejects malformed addresses and accidental prose", () => {
  for (const value of [
    "not-email",
    "a@",
    "a@host",
    "hello user@example.com",
    "a..b@example.com",
    ".a@example.com",
    "a@-example.com",
    "a@exam_ple.com",
    "a @example.com",
  ])
    assert.equal(context.extractEmail(value), null);
});
test("retry after a write but before acknowledgement does not duplicate rows", () => {
  let rows = [["Email", "UTC", "ID"]],
    offset = "0",
    fail = true;
  const scriptProps = {
    getProperty: (key) => (key === "BOT_TOKEN" ? "test" : offset),
    setProperty: (k, v) => {
      offset = v;
    },
  };
  const sheet = {
    getLastRow: () => rows.length,
    getRange: (row, col, n) => ({
      getValues: () =>
        rows.slice(row - 1, row - 1 + n).map((r) => [r[col - 1]]),
      setValues: (values) => {
        rows.push(...values);
      },
    }),
  };
  const c = vm.createContext({
    PropertiesService: { getScriptProperties: () => scriptProps },
    LockService: {
      getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }),
    },
    SpreadsheetApp: {
      openById: () => ({ getSheetByName: () => sheet }),
      flush: () => {},
    },
    UrlFetchApp: {
      fetch: (url) => {
        if (url.endsWith("/sendMessage") && fail) {
          fail = false;
          throw Error("offline");
        }
        return {
          getContentText: () =>
            JSON.stringify({
              ok: true,
              result: url.endsWith("/getUpdates")
                ? [
                    {
                      update_id: 41,
                      message: {
                        chat: { type: "private", id: 10 },
                        text: "test@example.com",
                      },
                    },
                  ]
                : {},
            }),
          getResponseCode: () => 200,
        };
      },
    },
  });
  vm.runInContext(source, c);
  assert.throws(() => c.pollTelegram(), /offline/);
  assert.equal(rows.length, 2);
  assert.equal(offset, "0");
  c.pollTelegram();
  assert.equal(rows.length, 2);
  assert.equal(offset, "42");
  assert.equal(rows[1][0], "'test@example.com");
});
