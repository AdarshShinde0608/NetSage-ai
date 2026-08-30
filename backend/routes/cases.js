const express = require('express');
const router = express.Router();
const { getDb } = require('../db/database');

// GET /api/cases — list all cases (with optional filters)
router.get('/', async (req, res, next) => {
  try {
    const db = await getDb();
    const { category, severity, search } = req.query;
    let cases = db.prepare('SELECT * FROM cases').all();

    if (category) cases = cases.filter(c => c.category === category);
    if (severity)  cases = cases.filter(c => c.severity === severity);
    if (search)    cases = cases.filter(c =>
      (c.symptom || '').toLowerCase().includes(search.toLowerCase()) ||
      (c.expected_fault || '').toLowerCase().includes(search.toLowerCase())
    );

    // Attach diagnosis/review status
    const enriched = cases.map(c => {
      const d = db.prepare('SELECT comparison_status FROM diagnoses WHERE case_id = ?').get(c.id);
      const r = db.prepare('SELECT decision FROM reviews WHERE case_id = ?').get(c.id);
      return { ...c, comparison_status: d?.comparison_status || null, decision: r?.decision || null };
    });

    res.json({ cases: enriched, total: enriched.length });
  } catch (err) { next(err); }
});

// GET /api/cases/:id — case detail
router.get('/:id', async (req, res, next) => {
  try {
    const db = await getDb();
    const c = db.prepare('SELECT * FROM cases WHERE id = ?').get(req.params.id);
    if (!c) return res.status(404).json({ error: 'Case not found' });
    const diagnosis     = db.prepare('SELECT * FROM diagnoses WHERE case_id = ?').get(req.params.id);
    const review        = db.prepare('SELECT * FROM reviews WHERE case_id = ?').get(req.params.id);
    const verification  = db.prepare('SELECT * FROM verifications WHERE case_id = ?').get(req.params.id);
    res.json({ case: c, diagnosis, review, verification });
  } catch (err) { next(err); }
});

// POST /api/cases/:id/diagnose — run rule engine + AI
router.post('/:id/diagnose', async (req, res, next) => {
  try {
    const db = await getDb();
    const caseRecord = db.prepare('SELECT * FROM cases WHERE id = ?').get(req.params.id);
    if (!caseRecord) return res.status(404).json({ error: 'Case not found' });

    const { runRuleEngine, buildRuleInput } = require('../services/ruleEngineService');
    const { getDiagnosis } = require('../services/geminiService');
    const { compare } = require('../services/comparisonService');
    const { v4: uuidv4 } = require('uuid');

    const ruleInput = buildRuleInput(caseRecord);
    const pythonResult = await runRuleEngine(ruleInput);
    const failedFindings = (pythonResult.findings || []).filter(f => f.status === 'FAIL');

    const { diagnosis } = await getDiagnosis(caseRecord, failedFindings);
    const comparison = compare(diagnosis, pythonResult);

    const diagId = uuidv4();
    db.prepare(`
      INSERT OR REPLACE INTO diagnoses
        (id, case_id, root_cause, confidence, osi_layer, severity, evidence, python_findings,
         next_command, fix_steps, reasoning_summary, python_raw, comparison_status, comparison_detail)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    `).run(
      diagId, caseRecord.id,
      diagnosis.root_cause, diagnosis.confidence, diagnosis.osi_layer, diagnosis.severity,
      JSON.stringify(diagnosis.evidence || []),
      JSON.stringify(failedFindings.map(f => f.finding)),
      diagnosis.next_command,
      JSON.stringify(diagnosis.fix_steps || []),
      diagnosis.reasoning_summary,
      JSON.stringify(pythonResult),
      comparison.status, comparison.detail,
    );

    res.json({ case_id: caseRecord.id, diagnosis, python_result: pythonResult, comparison, diagnosis_id: diagId });
  } catch (err) { next(err); }
});

module.exports = router;
