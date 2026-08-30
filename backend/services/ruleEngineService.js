const { spawn } = require('child_process');
const path = require('path');

const RULES_DIR = path.join(__dirname, '../../rules');
const PYTHON = process.env.PYTHON_CMD || 'python';

/**
 * Run the Python rule engine against a case input.
 * @param {Object} caseInput - Rule engine input JSON
 * @returns {Promise<Object>} - Rule engine output {summary, findings}
 */
function runRuleEngine(caseInput) {
  return new Promise((resolve, reject) => {
    const scriptPath = path.join(RULES_DIR, 'rule_engine.py');
    const proc = spawn(PYTHON, [scriptPath], {
      cwd: RULES_DIR,
    });

    let stdout = '';
    let stderr = '';

    proc.stdin.write(JSON.stringify(caseInput));
    proc.stdin.end();

    proc.stdout.on('data', (data) => { stdout += data.toString(); });
    proc.stderr.on('data', (data) => { stderr += data.toString(); });

    proc.on('close', (code) => {
      if (code !== 0) {
        console.error('[RuleEngine] Python error:', stderr);
        // Return a safe fallback instead of rejecting
        resolve({
          summary: {
            case_id: caseInput.case_id || 'UNKNOWN',
            total_rules_run: 0,
            failed: 0,
            passed: 0,
            overall_status: 'ERROR',
            highest_severity: 'NONE',
            primary_finding: `Rule engine error: ${stderr.slice(0, 200)}`,
            primary_rule: null,
          },
          findings: [],
        });
        return;
      }

      try {
        const result = JSON.parse(stdout);
        resolve(result);
      } catch (e) {
        reject(new Error(`Failed to parse rule engine output: ${e.message}\nOutput: ${stdout.slice(0, 500)}`));
      }
    });

    proc.on('error', (err) => {
      console.error('[RuleEngine] Failed to spawn Python:', err.message);
      resolve({
        summary: {
          case_id: caseInput.case_id || 'UNKNOWN',
          total_rules_run: 0,
          failed: 0,
          passed: 0,
          overall_status: 'ERROR',
          highest_severity: 'NONE',
          primary_finding: `Could not run rule engine: ${err.message}`,
          primary_rule: null,
        },
        findings: [],
      });
    });
  });
}

/**
 * Build rule engine input from a case DB record.
 */
function buildRuleInput(caseRecord) {
  const category = (caseRecord.category || '').toLowerCase();
  const showOutput = caseRecord.show_output || '';

  return {
    case_id: caseRecord.id,
    category,
    show_output: showOutput,
    // These will be auto-detected from show output by the rule engine
    devices: [],
    required_vlans: category === 'vlan' ? [10, 20, 30] : [],
    required_destinations: category === 'routing' ? extractDestinations(showOutput) : [],
    pool_config: category === 'dhcp' ? parseDhcpConfig(showOutput) : {},
    acl_context: category === 'acl' ? {} : undefined,
  };
}

function extractDestinations(showOutput) {
  // Try to extract missing destination from show output description
  const match = showOutput.match(/(\d+\.\d+\.\d+\.\d+\/\d+)/g);
  if (!match) return [];
  // Return destinations mentioned but not as 'directly connected'
  const notConnected = showOutput
    .split('\n')
    .filter(l => !l.toLowerCase().includes('directly connected') && l.match(/\d+\.\d+\.\d+\.\d+\/\d+/))
    .flatMap(l => l.match(/(\d+\.\d+\.\d+\.\d+\/\d+)/g) || []);
  return [...new Set(notConnected)];
}

function parseDhcpConfig(showOutput) {
  const config = {};
  for (const line of showOutput.split('\n')) {
    const netM = line.match(/Network[:\s]+([\d.]+)[\/\s]+([\d.]+)/);
    const gwM = line.match(/Default[-\s]?[Rr]outer[:\s]+([\d.]+)/i);
    const exclM = line.match(/([\d.]+)\s+-\s+([\d.]+)/);
    if (netM) config.network = `${netM[1]}/${netM[2]}`;
    if (gwM) config.default_router = gwM[1];
    if (exclM) {
      const ranges = config.excluded_ranges || [];
      ranges.push([exclM[1], exclM[2]]);
      config.excluded_ranges = ranges;
    }
  }
  return config;
}

module.exports = { runRuleEngine, buildRuleInput };
