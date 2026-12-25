/*
 * LearnX logbook: receives entries from the LearnX server and writes them into this
 * Google Sheet. Paste it into Extensions > Apps Script and follow README.md.
 */
const KEY = "PASTE_YOUR_KEY_HERE";     // the same text as LOGBOOK_SHEET_KEY in .env

const SHEETS = {
  Logbook: ["ID", "Time", "Teacher", "Who", "What", "Course", "Detail"],
  Tasks: ["ID", "Teacher", "For", "Task", "Course", "Finish by", "Status", "Finished on"],
};

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    const data = JSON.parse(e.postData.contents);
    if (KEY === "PASTE_YOUR_KEY_HERE" || data.key !== KEY) return answer({ ok: false, error: "The key in the Apps Script and in .env are not the same" });
    lock.waitLock(20000);
    write("Logbook", data.log || [], [1]);
    write("Tasks", data.tasks || [], [7]);
    return answer({ ok: true, link: SpreadsheetApp.getActiveSpreadsheet().getUrl() });
  } catch (err) {
    return answer({ ok: false, error: "Apps Script: " + err.message });
  } finally {
    lock.releaseLock();
  }
}

/* A row whose ID is already in the sheet is replaced, a new one is added below. */
function write(name, rows, dateColumns) {
  const file = SpreadsheetApp.getActiveSpreadsheet();
  const head = SHEETS[name];
  let sheet = file.getSheetByName(name);
  if (!sheet) {
    sheet = file.insertSheet(name);
    sheet.getRange(1, 1, 1, head.length).setValues([head]).setFontWeight("bold").setBackground("#e0e7ff");
    sheet.setFrozenRows(1);
  }
  if (!rows.length) return;
  const last = sheet.getLastRow();
  const known = {};
  if (last > 1) sheet.getRange(2, 1, last - 1, 1).getValues().forEach((row, i) => { known[row[0]] = i + 2; });
  const added = [];
  rows.forEach((row) => {
    const cells = head.map((_, i) => dateColumns.indexOf(i) >= 0 && row[i] ? new Date(row[i]) : plain(row[i]));
    if (known[row[0]]) sheet.getRange(known[row[0]], 1, 1, head.length).setValues([cells]);
    else added.push(cells);
  });
  if (added.length) sheet.getRange(last + 1, 1, added.length, head.length).setValues(added);
}

/* A text that starts like a formula stays a text. */
function plain(value) {
  const text = String(value == null ? "" : value);
  return /^[=+\-@\t\r]/.test(text) ? "'" + text : text;
}

function answer(body) {
  return ContentService.createTextOutput(JSON.stringify(body)).setMimeType(ContentService.MimeType.JSON);
}
