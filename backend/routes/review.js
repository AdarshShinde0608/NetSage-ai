const express = require('express');
const router = express.Router();
const { getDb } = require('../db/database');
const { v4: uuidv4 } = require('uuid');

router.post('/:caseId', async (req, res, next) => {
  try {
    const db = await getDb();
    const { decision, final_diagnosis, reason, reviewer } = req.body;
    if (!['ACCEPTED','EDITED','REJECTED'].includes(decision))
      return res.status(400).json({ error: 'decision must be ACCEPTED, EDITED, or REJECTED' });
    if (decision === 'EDITED' && !final_diagnosis)
      return res.status(400).json({ error: 'final_diagnosis required when EDITED' });

    const caseRecord = db.prepare('SELECT id FROM cases WHERE id = ?').get(req.params.caseId);
    if (!caseRecord) return res.status(404).json({ error: 'Case not found' });
    const diagnosis = db.prepare('SELECT id, root_cause FROM diagnoses WHERE case_id = ?').get(req.params.caseId);

    const reviewId = uuidv4();
    db.prepare(`INSERT OR REPLACE INTO reviews (id,case_id,diagnosis_id,decision,ai_diagnosis,final_diagnosis,reason,reviewer) VALUES (?,?,?,?,?,?,?,?)`).run(
      reviewId, req.params.caseId, diagnosis?.id || null, decision,
      diagnosis?.root_cause || '',
      decision === 'ACCEPTED' ? diagnosis?.root_cause : (final_diagnosis || ''),
      reason || '', reviewer || 'Human Reviewer',
    );
    res.json({ review_id: reviewId, case_id: req.params.caseId, decision, message: `Review recorded: ${decision}` });
  } catch (err) { next(err); }
});

router.get('/:caseId', async (req, res, next) => {
  try {
    const db = await getDb();
    const r = db.prepare('SELECT * FROM reviews WHERE case_id = ?').get(req.params.caseId);
    if (!r) return res.status(404).json({ error: 'No review found.' });
    res.json(r);
  } catch (err) { next(err); }
});

router.get('/', async (req, res, next) => {
  try {
    const db = await getDb();
    const { decision } = req.query;
    let reviews = db.prepare('SELECT r.*, c.category, c.symptom, c.severity FROM reviews r JOIN cases c ON r.case_id = c.id ORDER BY r.reviewed_at DESC').all();
    if (decision) reviews = reviews.filter(r => r.decision === decision);
    res.json({ reviews, total: reviews.length });
  } catch (err) { next(err); }
});

router.post('/:caseId/verify', async (req, res, next) => {
  try {
    const db = await getDb();
    const { ping_result, route_present, interface_status, network_status, notes } = req.body;
    const review = db.prepare('SELECT id FROM reviews WHERE case_id = ?').get(req.params.caseId);
    const verifyId = uuidv4();
    db.prepare(`INSERT INTO verifications (id,case_id,review_id,ping_result,route_present,interface_status,network_status,notes) VALUES (?,?,?,?,?,?,?,?)`).run(
      verifyId, req.params.caseId, review?.id || null,
      ping_result || 'NOT_TESTED', route_present ? 1 : 0,
      interface_status || '', network_status || 'UNRESOLVED', notes || '',
    );
    res.json({ verification_id: verifyId, case_id: req.params.caseId, network_status });
  } catch (err) { next(err); }
});

module.exports = router;
