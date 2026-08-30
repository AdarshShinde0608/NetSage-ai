const express = require('express');
const router = express.Router();
const { chatWithNetSage } = require('../services/geminiService');

// POST /api/chat
router.post('/', async (req, res, next) => {
  try {
    const { message, history = [] } = req.body;
    if (!message || typeof message !== 'string') {
      return res.status(400).json({ error: 'message is required' });
    }

    const { success, response, modelUsed } = await chatWithNetSage(message, history);
    res.json({ success, response, model_used: modelUsed, timestamp: new Date().toISOString() });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
