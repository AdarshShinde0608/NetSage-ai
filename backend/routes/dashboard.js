const express = require('express');
const router = express.Router();
const { getDb } = require('../db/database');

router.get('/stats', async (req, res, next) => {
  try {
    const db = await getDb();

    const totalCases    = db.prepare('SELECT COUNT(*) as n FROM cases').get()?.n || 0;
    const totalDiag     = db.prepare('SELECT COUNT(*) as n FROM diagnoses').get()?.n || 0;
    const totalVerified = db.prepare('SELECT COUNT(*) as n FROM verifications').get()?.n || 0;
    const reviews       = db.prepare('SELECT * FROM reviews').all();
    const totalReviewed = reviews.length;
    const accepted  = reviews.filter(r => r.decision === 'ACCEPTED').length;
    const edited    = reviews.filter(r => r.decision === 'EDITED').length;
    const rejected  = reviews.filter(r => r.decision === 'REJECTED').length;

    const agr = totalReviewed > 0 ? Math.round((accepted / totalReviewed) * 100) : null;
    const cor = totalReviewed > 0 ? Math.round(((edited + rejected) / totalReviewed) * 100) : null;

    // Category distribution
    const allCases  = db.prepare('SELECT category FROM cases').all();
    const catMap = {};
    allCases.forEach(c => { catMap[c.category] = (catMap[c.category] || 0) + 1; });
    const byCategory = Object.entries(catMap).map(([category, count]) => ({ category, count })).sort((a,b) => b.count - a.count);

    // Severity distribution
    const sevMap = {};
    db.prepare('SELECT severity FROM cases').all().forEach(c => { sevMap[c.severity] = (sevMap[c.severity]||0)+1; });
    const bySeverity = Object.entries(sevMap).map(([severity,count]) => ({ severity, count }));

    // Comparison distribution
    const cmpMap = {};
    db.prepare('SELECT comparison_status FROM diagnoses').all().forEach(d => { cmpMap[d.comparison_status] = (cmpMap[d.comparison_status]||0)+1; });
    const byComparison = Object.entries(cmpMap).map(([comparison_status,count]) => ({ comparison_status, count }));

    // Recent reviews (join)
    const allReviewsFull = db.prepare('SELECT r.*, c.symptom, c.category FROM reviews r JOIN cases c ON r.case_id = c.id ORDER BY r.reviewed_at DESC').all();
    const recentReviews = allReviewsFull.slice(0, 5);
    const corrections   = allReviewsFull.filter(r => r.decision === 'EDITED').slice(0, 10);

    res.json({
      totals: { cases: totalCases, reviewed: totalReviewed, diagnosed: totalDiag, verified: totalVerified },
      review_summary: { accepted, edited, rejected, total_reviewed: totalReviewed },
      ai_performance: { agreement_rate: agr, correction_rate: cor, human_corrections: edited + rejected },
      distributions: { by_category: byCategory, by_severity: bySeverity, by_comparison: byComparison },
      recent_reviews: recentReviews,
      corrections,
    });
  } catch (err) { next(err); }
});

module.exports = router;
