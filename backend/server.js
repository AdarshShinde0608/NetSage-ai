const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '..', '.env') });
require('dotenv').config();
const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const morgan = require('morgan');

const { initDatabase, seedFromCSV } = require('./db/seed');

// Routes
const casesRouter = require('./routes/cases');
const diagnosisRouter = require('./routes/diagnosis');
const reviewRouter = require('./routes/review');
const dashboardRouter = require('./routes/dashboard');
const chatRouter = require('./routes/chat');
const pktRouter = require('./routes/pkt');

const app = express();
const PORT = process.env.PORT || 3001;

// ─── Middleware ────────────────────────────────────────────────────────────────
app.use(helmet({ contentSecurityPolicy: false }));
app.use(cors({
  origin: process.env.CORS_ORIGIN || 'http://localhost:5173',
  methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
  allowedHeaders: ['Content-Type', 'Authorization'],
}));
app.use(morgan('dev'));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// ─── Serve static frontend in production ──────────────────────────────────────
if (process.env.NODE_ENV === 'production') {
  const frontendPath = path.join(__dirname, '..', 'dashboard', 'dist');
  app.use(express.static(frontendPath));
}

// ─── API Routes ───────────────────────────────────────────────────────────────
app.use('/api/cases', casesRouter);
app.use('/api/diagnosis', diagnosisRouter);
app.use('/api/review', reviewRouter);
app.use('/api/dashboard', dashboardRouter);
app.use('/api/chat', chatRouter);
app.use('/api/pkt', pktRouter);

// ─── Health Check ─────────────────────────────────────────────────────────────
app.get('/api/health', (req, res) => {
  res.json({
    status: 'ok',
    service: 'NetSage AI Backend',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
  });
});

// ─── Catch-all for SPA in production ─────────────────────────────────────────
if (process.env.NODE_ENV === 'production') {
  app.get('*', (req, res) => {
    res.sendFile(path.join(__dirname, '..', 'dashboard', 'dist', 'index.html'));
  });
}

// ─── Global Error Handler ─────────────────────────────────────────────────────
app.use((err, req, res, next) => {
  console.error('[ERROR]', err.stack || err.message);
  res.status(err.status || 500).json({
    error: err.message || 'Internal server error',
    ...(process.env.NODE_ENV === 'development' && { stack: err.stack }),
  });
});

// ─── Start ────────────────────────────────────────────────────────────────────
async function start() {
  try {
    initDatabase();
    await seedFromCSV();
    app.listen(PORT, () => {
      console.log(`\n🌐 NetSage AI Backend running on http://localhost:${PORT}`);
      console.log(`   Environment: ${process.env.NODE_ENV || 'development'}`);
      console.log(`   API docs:    http://localhost:${PORT}/api/health\n`);
    });
  } catch (err) {
    console.error('Failed to start server:', err);
    process.exit(1);
  }
}

start();
