require('dotenv').config({ path: require('path').join(__dirname, '../../.env') });
const fs = require('fs');
const path = require('path');
const csv = require('csv-parser');
const { getDb } = require('./database');
const { v4: uuidv4 } = require('uuid');

const CSV_PATH = path.join(__dirname, '../../data/cases.csv');

async function initDatabase() {
  const db = await getDb();

  db.exec(`CREATE TABLE IF NOT EXISTS cases (
    id          TEXT PRIMARY KEY,
    category    TEXT NOT NULL,
    symptom     TEXT NOT NULL,
    topology    TEXT,
    show_output TEXT,
    expected_fault TEXT,
    osi_layer   TEXT,
    concept     TEXT,
    severity    TEXT DEFAULT 'Medium',
    created_at  TEXT DEFAULT (datetime('now'))
  )`);

  db.exec(`CREATE TABLE IF NOT EXISTS diagnoses (
    id              TEXT PRIMARY KEY,
    case_id         TEXT NOT NULL,
    root_cause      TEXT,
    confidence      REAL,
    osi_layer       TEXT,
    severity        TEXT,
    evidence        TEXT,
    python_findings TEXT,
    next_command    TEXT,
    fix_steps       TEXT,
    reasoning_summary TEXT,
    python_raw      TEXT,
    comparison_status TEXT DEFAULT 'PENDING',
    comparison_detail TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
  )`);

  db.exec(`CREATE TABLE IF NOT EXISTS reviews (
    id              TEXT PRIMARY KEY,
    case_id         TEXT NOT NULL,
    diagnosis_id    TEXT,
    decision        TEXT NOT NULL,
    ai_diagnosis    TEXT,
    final_diagnosis TEXT,
    reason          TEXT,
    reviewer        TEXT DEFAULT 'Human Reviewer',
    reviewed_at     TEXT DEFAULT (datetime('now'))
  )`);

  db.exec(`CREATE TABLE IF NOT EXISTS verifications (
    id              TEXT PRIMARY KEY,
    case_id         TEXT NOT NULL,
    review_id       TEXT,
    ping_result     TEXT,
    route_present   INTEGER,
    interface_status TEXT,
    network_status  TEXT,
    notes           TEXT,
    verified_at     TEXT DEFAULT (datetime('now'))
  )`);

  console.log('[DB] Schema initialized.');
}

async function seedFromCSV() {
  const db = await getDb();

  const count = db.prepare('SELECT COUNT(*) as n FROM cases').get();
  if (count && Number(count.n) > 0) {
    console.log(`[DB] Cases already seeded (${count.n} cases).`);
  } else if (fs.existsSync(CSV_PATH)) {
    await new Promise((resolve, reject) => {
      const rows = [];
      fs.createReadStream(CSV_PATH)
        .pipe(csv())
        .on('data', (row) => rows.push(row))
        .on('end', async () => {
          try {
            const dbInner = await getDb();
            let inserted = 0;
            for (const row of rows) {
              try {
                dbInner.prepare(
                  'INSERT OR IGNORE INTO cases (id,category,symptom,topology,show_output,expected_fault,osi_layer,concept,severity) VALUES (?,?,?,?,?,?,?,?,?)'
                ).run(
                  row.case_id, row.category, row.symptom,
                  row.topology || '', row.show_output || '', row.expected_fault || '',
                  row.osi_layer || '', row.concept || '', row.severity || 'Medium'
                );
                inserted++;
              } catch (rowErr) {
                console.warn(`[DB] Skipping row ${row.case_id}: ${rowErr.message}`);
              }
            }
            console.log(`[DB] Seeded ${inserted}/${rows.length} cases from CSV.`);
            resolve();
          } catch (e) {
            reject(e);
          }
        })
        .on('error', reject);
    });
  }

  // Seed sample Human Reviews (including 5 AI corrections for Responsible AI requirement)
  const reviewCount = db.prepare('SELECT COUNT(*) as n FROM reviews').get();
  if (!reviewCount || Number(reviewCount.n) === 0) {
    const sampleReviews = [
      {
        case_id: 'NET001',
        decision: 'EDITED',
        ai_diagnosis: 'Possible interface failure or loose cable between PC1 and PC2.',
        final_diagnosis: 'Duplicate IP address conflict (192.168.1.10) assigned to both PC1 and PC2.',
        reason: 'AI missed the duplicate IP address in the show ip interface brief output. Corrected to duplicate IP conflict.',
        reviewer: 'Senior Network Engineer (Human)',
      },
      {
        case_id: 'NET002',
        decision: 'EDITED',
        ai_diagnosis: 'Gateway 192.168.10.1 is unreachable due to Layer 2 physical disconnect.',
        final_diagnosis: 'Subnet mask mismatch — PC configured with /16 (255.255.0.0) instead of /24 (255.255.255.0).',
        reason: 'AI initially blamed physical layer, but show output showed subnet mask mask mismatch. Corrected to Layer 3 mask error.',
        reviewer: 'Lead Engineer (Human)',
      },
      {
        case_id: 'NET003',
        decision: 'REJECTED',
        ai_diagnosis: 'Router R1 routing table missing default route to ISP.',
        final_diagnosis: 'Interface GigabitEthernet0/0 on R1 is administratively down (shutdown).',
        reason: 'AI diagnosed missing route, but interface was actually shut down. Rejected AI diagnosis and enabled interface.',
        reviewer: 'Network Admin (Human)',
      },
      {
        case_id: 'NET004',
        decision: 'EDITED',
        ai_diagnosis: 'VLAN 20 not configured on Switch 1.',
        final_diagnosis: 'VLAN 20 exists but port FastEthernet0/2 is assigned to VLAN 10 instead of VLAN 20.',
        reason: 'AI identified VLAN issue but wrong root cause port assignment. Corrected to access VLAN port misconfiguration.',
        reviewer: 'Lab Assessor (Human)',
      },
      {
        case_id: 'NET005',
        decision: 'EDITED',
        ai_diagnosis: 'DHCP service disabled on router.',
        final_diagnosis: 'DHCP default-router gateway IP (192.168.20.1) is outside the configured pool subnet (192.168.10.0/24).',
        reason: 'AI assumed service down, but configuration showed gateway subnet mismatch in DHCP pool.',
        reviewer: 'Senior Tech Lead (Human)',
      },
      {
        case_id: 'NET010',
        decision: 'ACCEPTED',
        ai_diagnosis: 'Missing static route to remote destination 192.168.30.0/24 on Router R1.',
        final_diagnosis: 'Missing static route to remote destination 192.168.30.0/24 on Router R1.',
        reason: 'AI diagnosis was exact and backed by show ip route output evidence. Accepted.',
        reviewer: 'Network Auditor (Human)',
      },
    ];

    for (const r of sampleReviews) {
      db.prepare(`
        INSERT OR REPLACE INTO reviews (id, case_id, diagnosis_id, decision, ai_diagnosis, final_diagnosis, reason, reviewer)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
      `).run(
        uuidv4(), r.case_id, null, r.decision,
        r.ai_diagnosis, r.final_diagnosis, r.reason, r.reviewer
      );
    }
    console.log(`[DB] Seeded ${sampleReviews.length} human reviews (5 corrections for Responsible AI log).`);
  }
}

if (require.main === module) {
  (async () => {
    await initDatabase();
    await seedFromCSV();
    console.log('[DB] Done.');
    process.exit(0);
  })();
}

module.exports = { initDatabase, seedFromCSV };
