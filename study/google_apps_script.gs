/**
 * Google Apps Script Web App collector for the Phase 4 Prolog Naming Study.
 *
 * Setup (2 minutes):
 *   1. Open https://sheets.new to create a private Google Sheet (e.g., "Prolog Naming Study Responses").
 *   2. Click Extensions -> Apps Script, delete any default code, and paste this entire file.
 *   3. Click Save (Ctrl/Cmd+S), then Deploy -> New deployment -> Web app:
 *        - Execute as: Me
 *        - Who has access: Anyone
 *   4. Authorize when prompted, copy the Web App URL (ends with /exec), and paste it into
 *      `SUBMIT_ENDPOINT` inside `study/config.js`.
 */

const HEADERS = [
  "submitted_at_utc",
  "participant_id",
  "latin_group",
  "experience_level",
  "years_prolog",
  "recruitment_source",
  "qp_score",
  "bug_score",
  "artifact_score",
  "final_comment",
  "payload_json",
];

function _ensureHeaders(sheet) {
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(HEADERS);
    sheet.setFrozenRows(1);
  }
}

function _jsonOut(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(
    ContentService.MimeType.JSON
  );
}

function doGet() {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  _ensureHeaders(sheet);
  const count = Math.max(0, sheet.getLastRow() - 1);
  return _jsonOut({
    ok: true,
    service: "predicate_naming_phase4_collector",
    responses_recorded: count,
  });
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(15000);
  try {
    const raw = (e && e.postData && e.postData.contents) ? e.postData.contents : "";
    if (!raw) {
      return _jsonOut({ ok: false, error: "Empty request body" });
    }
    const data = JSON.parse(raw);

    // Basic structural check to reject stray bots/crawlers
    if (
      !data ||
      typeof data.participant_id !== "string" ||
      !Array.isArray(data.query_prediction)
    ) {
      return _jsonOut({ ok: false, error: "Invalid study payload" });
    }

    const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    _ensureHeaders(sheet);

    // Idempotent deduplication by participant_id (safe against retries / double clicks)
    const lastRow = sheet.getLastRow();
    if (lastRow > 1) {
      const existingIds = sheet
        .getRange(2, 2, lastRow - 1, 1)
        .getValues()
        .map((r) => String(r[0]));
      if (existingIds.indexOf(String(data.participant_id)) !== -1) {
        return _jsonOut({
          ok: true,
          duplicate: true,
          participant_id: data.participant_id,
        });
      }
    }

    const bg = data.background || {};
    const qp = Array.isArray(data.query_prediction) ? data.query_prediction : [];
    const bug = Array.isArray(data.bug_spotting) ? data.bug_spotting : [];
    const art = Array.isArray(data.artifact_triage) ? data.artifact_triage : [];

    const qpScore = `${qp.filter((r) => r && r.is_correct).length}/${qp.length}`;
    const bugScore = `${bug.filter((r) => r && r.is_correct).length}/${bug.length}`;
    const artScore = `${art.filter((r) => r && r.is_correct).length}/${art.length}`;

    sheet.appendRow([
      new Date().toISOString(),
      data.participant_id,
      data.latin_group || "",
      bg.experience_level || "",
      bg.years_prolog || "",
      bg.recruitment_source || "",
      qpScore,
      bugScore,
      artScore,
      data.final_comment || "",
      raw,
    ]);

    return _jsonOut({
      ok: true,
      duplicate: false,
      participant_id: data.participant_id,
    });
  } catch (err) {
    return _jsonOut({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}
