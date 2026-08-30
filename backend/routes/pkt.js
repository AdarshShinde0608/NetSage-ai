const express = require('express');
const router = express.Router();
const multer = require('multer');
const { spawn } = require('child_process');
const path = require('path');
const { v4: uuidv4 } = require('uuid');
const { getDb } = require('../db/database');
const { runRuleEngine, buildRuleInput } = require('../services/ruleEngineService');
const { getDiagnosis } = require('../services/geminiService');
const { compare } = require('../services/comparisonService');

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: 25 * 1024 * 1024 } // 25MB limit
});

const RULES_DIR = path.join(__dirname, '../../rules');
const PYTHON = process.env.PYTHON_CMD || 'python';

/**
 * Execute Python pkt_handler to parse, patch, or generate solution scripts
 */
function callPktHandler(action, fileBuffer, fixCommands = []) {
  return new Promise((resolve, reject) => {
    const runnerCode = `
import sys, json, base64
from pkt_handler import parse_pkt_devices, patch_pkt_bytes, generate_solution_script

action = sys.argv[1]
raw_b64 = sys.stdin.read()
file_bytes = base64.b64decode(raw_b64)

if action == 'parse':
    res = parse_pkt_devices(file_bytes)
    print(json.dumps(res))
elif action == 'script':
    cmds = json.loads(sys.argv[2]) if len(sys.argv) > 2 else []
    script_text = generate_solution_script(cmds)
    sys.stdout.write(script_text)
elif action == 'patch':
    cmds = json.loads(sys.argv[2]) if len(sys.argv) > 2 else []
    patched_bytes = patch_pkt_bytes(file_bytes, cmds)
    sys.stdout.buffer.write(patched_bytes)
`;

    const proc = spawn(PYTHON, ['-c', runnerCode, action, JSON.stringify(fixCommands)], { cwd: RULES_DIR });
    
    let stdoutChunks = [];
    let stderrStr = '';

    proc.stdin.write(fileBuffer.toString('base64'));
    proc.stdin.end();

    proc.stdout.on('data', (chunk) => stdoutChunks.push(chunk));
    proc.stderr.on('data', (data) => { stderrStr += data.toString(); });

    proc.on('close', (code) => {
      const outputBuffer = Buffer.concat(stdoutChunks);
      if (code !== 0) {
        return reject(new Error(`Python pkt_handler error: ${stderrStr}`));
      }
      if (action === 'parse') {
        try {
          resolve(JSON.parse(outputBuffer.toString('utf-8')));
        } catch (e) {
          reject(new Error(`Failed to parse Python output: ${e.message}\nOutput was: ${outputBuffer.toString('utf-8').slice(0, 500)}\nStderr: ${stderrStr}`));
        }
      } else if (action === 'script') {
        resolve(outputBuffer.toString('utf-8'));
      } else {
        resolve(outputBuffer);
      }
    });

    proc.on('error', (err) => reject(err));
  });
}

// POST /api/pkt/analyze — Upload & analyze a Cisco Packet Tracer .pkt file
router.post('/analyze', upload.single('pkt_file'), async (req, res, next) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No .pkt file provided. Please upload a Packet Tracer scenario file.' });
    }

    const fileBuffer = req.file.buffer;
    const filename = req.file.originalname;
    const userSymptom = req.body.symptom || '';

    // 1. Deep extraction of device topology and configuration evidence from .pkt binary
    const parsedData = await callPktHandler('parse', fileBuffer);

    const caseId = `PKT-${Date.now().toString().slice(-6)}`;
    const category = req.body.category || 'PacketTracer';

    // Build rich topology description from actual parsed data
    const topoDesc = parsedData.topology || `Packet Tracer scenario: ${filename}`;
    const showOut = parsedData.show_output || 'No configuration extracted from binary';

    // Build a comprehensive symptom context for AI that includes file insights
    const parsedInfo = parsedData.file_overview || {};
    const deviceNames = (parsedData.hostnames || []).join(', ') || 'Unknown devices (binary not fully parseable)';
    const subnetList = (parsedInfo.subnets_discovered || []).join(', ') || 'Not extracted';
    const shutdownIfaces = (parsedData.shutdown_interfaces || []).join(', ');

    let enrichedSymptom = userSymptom ? `User Problem: "${userSymptom}"\n\n` : '';
    enrichedSymptom += `=== PACKET TRACER FILE CONTEXT ===\n`;
    enrichedSymptom += `File: ${filename} | Size: ${parsedInfo.file_size_kb || '?'} KB | Format: ${parsedInfo.format || 'binary'}\n`;
    enrichedSymptom += `Devices Discovered: ${deviceNames}\n`;
    enrichedSymptom += `Subnets: ${subnetList}\n`;
    enrichedSymptom += `Static Routes: ${parsedInfo.static_routes_count ?? 'None'}\n`;
    enrichedSymptom += `Total Interfaces: ${parsedInfo.interfaces_total ?? 0} | Interfaces Down: ${parsedInfo.interfaces_down ?? 0}\n`;
    if (shutdownIfaces) enrichedSymptom += `⚠ SHUTDOWN INTERFACES: ${shutdownIfaces}\n`;
    if (parsedInfo.vlans_configured?.length > 0) enrichedSymptom += `VLANs: ${parsedInfo.vlans_configured.join(', ')}\n`;
    if (parsedInfo.dhcp_pools_count > 0) enrichedSymptom += `DHCP Pools: ${parsedInfo.dhcp_pools_count}\n`;
    if (parsedInfo.acls_count > 0) enrichedSymptom += `ACLs Configured: ${parsedInfo.acls_count}\n`;
    if (!parsedData.actually_parsed) {
      enrichedSymptom += `\n⚠ NOTE: This .pkt file uses a proprietary binary encoding. Config text extraction was limited.\n`;
      enrichedSymptom += `Please describe the problem in detail so AI can provide targeted guidance.\n`;
    }

    const caseRecord = {
      id: caseId,
      category,
      symptom: enrichedSymptom.trim(),
      topology: topoDesc,
      show_output: showOut,
      expected_fault: userSymptom || 'Perform a comprehensive network configuration audit and identify any issues',
      osi_layer: (parsedInfo.vlans_configured?.length > 0) ? 'Layer 2 / Layer 3' : 'Layer 3 (Network)',
      concept: 'Packet Tracer File Deep Analysis & Troubleshooting',
      severity: shutdownIfaces ? 'High' : ((parsedInfo.static_routes_count === 0 && (parsedData.hostnames?.length > 1)) ? 'High' : 'Medium')
    };

    // 2. Save case record in SQLite DB
    const db = await getDb();
    db.prepare(`
      INSERT OR REPLACE INTO cases (id, category, symptom, topology, show_output, expected_fault, osi_layer, concept, severity)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).run(
      caseRecord.id, caseRecord.category, caseRecord.symptom, caseRecord.topology,
      caseRecord.show_output, caseRecord.expected_fault, caseRecord.osi_layer,
      caseRecord.concept, caseRecord.severity
    );

    // 3. Build Rule Input with extracted device data & run Python Rule Engine
    const ruleInput = buildRuleInput(caseRecord);
    if (parsedData.devices?.length > 0) ruleInput.devices = parsedData.devices;
    if (parsedData.interfaces) ruleInput.interfaces = parsedData.interfaces;
    if (parsedData.routes) ruleInput.routes = parsedData.routes;
    if (parsedData.gateways) ruleInput.gateways = parsedData.gateways;

    const pythonResult = await runRuleEngine(ruleInput);
    const failedFindings = (pythonResult.findings || []).filter(f => f.status === 'FAIL');

    // 4. Run AI Diagnosis with Gemini — passes full extracted config as context
    const { diagnosis, modelUsed } = await getDiagnosis(caseRecord, failedFindings);
    const comparison = compare(diagnosis, pythonResult);

    // 5. Save diagnosis in SQLite DB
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
      comparison.status, comparison.detail
    );

    res.json({
      success: true,
      filename,
      case_id: caseId,
      file_overview: parsedData.file_overview,
      topology: parsedData.topology,
      hostnames: parsedData.hostnames,
      show_output: parsedData.show_output,
      interfaces: parsedData.interfaces,
      routes: parsedData.routes,
      gateways: parsedData.gateways,
      vlans: parsedData.vlans,
      dhcp_pools: parsedData.dhcp_pools,
      shutdown_interfaces: parsedData.shutdown_interfaces,
      actually_parsed: parsedData.actually_parsed,
      python_result: pythonResult,
      diagnosis,
      comparison,
      diagnosis_id: diagId,
      model_used: modelUsed || 'RuleEngine-Fallback'
    });
  } catch (err) {
    next(err);
  }
});

// POST /api/pkt/script — Download Cisco IOS Solution Script (.cfg) ready to paste into Packet Tracer CLI
router.post('/script', async (req, res, next) => {
  try {
    let fixSteps = [];
    if (req.body.fix_steps) {
      try {
        fixSteps = typeof req.body.fix_steps === 'string' ? JSON.parse(req.body.fix_steps) : req.body.fix_steps;
      } catch (e) {
        fixSteps = [req.body.fix_steps];
      }
    }

    const dummyBuf = Buffer.from('dummy');
    const scriptText = await callPktHandler('script', dummyBuf, fixSteps);

    res.setHeader('Content-Type', 'text/plain');
    res.setHeader('Content-Disposition', 'attachment; filename="solution_script.cfg"');
    res.send(scriptText);
  } catch (err) {
    next(err);
  }
});

// POST /api/pkt/remediate — Apply fixes to .pkt file and stream back patched binary file
router.post('/remediate', upload.single('pkt_file'), async (req, res, next) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No .pkt file provided for remediation.' });
    }

    let fixSteps = [];
    if (req.body.fix_steps) {
      try {
        fixSteps = typeof req.body.fix_steps === 'string' ? JSON.parse(req.body.fix_steps) : req.body.fix_steps;
      } catch (e) {
        fixSteps = [req.body.fix_steps];
      }
    }

    const patchedBuffer = await callPktHandler('patch', req.file.buffer, fixSteps);

    const originalName = req.file.originalname || 'scenario.pkt';
    const outputFilename = originalName.replace(/\.pkt$/i, '') + '_fixed.pkt';

    res.setHeader('Content-Type', 'application/octet-stream');
    res.setHeader('Content-Disposition', `attachment; filename="${outputFilename}"`);
    res.send(patchedBuffer);
  } catch (err) {
    next(err);
  }
});

module.exports = router;
