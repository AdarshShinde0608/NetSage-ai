const express = require('express');
const router = express.Router();
const { getDb } = require('../db/database');

function safeJSON(val, fallback) { try { return JSON.parse(val); } catch { return fallback; } }

router.get('/:caseId', async (req, res, next) => {
  try {
    const db = await getDb();
    const d = db.prepare('SELECT * FROM diagnoses WHERE case_id = ?').get(req.params.caseId);
    if (!d) return res.status(404).json({ error: 'No diagnosis found. Run /diagnose first.' });
    res.json({ ...d, evidence: safeJSON(d.evidence, []), python_findings: safeJSON(d.python_findings, []), fix_steps: safeJSON(d.fix_steps, []), python_raw: safeJSON(d.python_raw, {}) });
  } catch (err) { next(err); }
});

router.get('/:caseId/compare', async (req, res, next) => {
  try {
    const db = await getDb();
    const d = db.prepare('SELECT comparison_status, comparison_detail, root_cause, python_findings FROM diagnoses WHERE case_id = ?').get(req.params.caseId);
    if (!d) return res.status(404).json({ error: 'No diagnosis found.' });
    res.json({ case_id: req.params.caseId, comparison_status: d.comparison_status, comparison_detail: d.comparison_detail, ai_root_cause: d.root_cause, python_findings: safeJSON(d.python_findings, []) });
  } catch (err) { next(err); }
});

module.exports = router;
