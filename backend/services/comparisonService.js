/**
 * Comparison Engine
 * Compares AI root_cause against Python rule engine findings.
 * Returns MATCH, CONFLICT, or PARTIAL.
 */

// Keyword mapping: rule names → related fault terms
const RULE_KEYWORDS = {
  DUPLICATE_IP: ['duplicate ip', 'duplicate address', 'ip conflict', 'same ip'],
  SUBNET_MASK: ['subnet mask', 'wrong mask', 'incorrect mask', 'prefix length'],
  GATEWAY_CHECK: ['gateway', 'default gateway', 'wrong gateway', 'gateway mismatch'],
  INTERFACE_CHECK: ['interface', 'admin down', 'administratively down', 'interface down', 'shutdown'],
  VLAN_CHECK: ['vlan', 'missing vlan', 'vlan not created', 'vlan absent'],
  VLAN_TRUNK_CHECK: ['trunk', 'trunk vlan', 'allowed list', 'native vlan'],
  ROUTE_CHECK: ['route', 'missing route', 'routing', 'static route', 'no route', 'routing table'],
  DHCP_POOL_MISSING: ['dhcp', 'dhcp pool', 'no pool'],
  DHCP_GATEWAY_MISMATCH: ['dhcp gateway', 'wrong gateway dhcp', 'default-router'],
  DHCP_NO_ADDRESSES: ['dhcp excluded', 'no addresses', 'pool exhausted'],
  DHCP_CHECK: ['dhcp', 'dhcp pool', 'dhcp server'],
  ACL_CHECK: ['acl', 'access list', 'access-list', 'permit', 'deny'],
  ACL_PORT_BLOCKED: ['acl', 'port blocked', 'traffic blocked', 'http blocked', 'port 80'],
  ACL_ICMP_BLOCKED: ['icmp', 'ping blocked', 'icmp denied'],
};

function normalise(text) {
  return (text || '').toLowerCase().replace(/[_-]/g, ' ');
}

function matchesKeywords(aiText, keywords) {
  const norm = normalise(aiText);
  return keywords.some(kw => norm.includes(kw));
}

/**
 * Compare AI diagnosis against Python findings.
 * @param {Object} aiDiagnosis - AI output { root_cause, ... }
 * @param {Object} pythonResult - Rule engine output { summary, findings }
 * @returns {{ status: 'MATCH'|'CONFLICT'|'PARTIAL'|'NO_PYTHON_DATA', detail: string }}
 */
function compare(aiDiagnosis, pythonResult) {
  const failedRules = (pythonResult?.findings || []).filter(f => f.status === 'FAIL');

  if (!failedRules.length) {
    // Python found no issues
    if (aiDiagnosis?.root_cause && aiDiagnosis.root_cause !== 'AI diagnosis unavailable') {
      return {
        status: 'CONFLICT',
        detail: 'Python found no issues but AI identified a fault. Human review recommended.',
      };
    }
    return {
      status: 'MATCH',
      detail: 'Both Python and AI found no fault.',
    };
  }

  const aiText = [
    aiDiagnosis?.root_cause || '',
    aiDiagnosis?.reasoning_summary || '',
    ...(aiDiagnosis?.evidence || []),
  ].join(' ');

  const matchedRules = failedRules.filter(rule =>
    matchesKeywords(aiText, RULE_KEYWORDS[rule.rule] || [normalise(rule.rule)])
  );

  if (matchedRules.length === failedRules.length) {
    return {
      status: 'MATCH',
      detail: `AI and Python agree on ${matchedRules.length} issue(s): ${matchedRules.map(r => r.rule).join(', ')}`,
    };
  }

  if (matchedRules.length > 0) {
    const unmatchedRules = failedRules.filter(r => !matchedRules.includes(r));
    return {
      status: 'PARTIAL',
      detail: `AI matches ${matchedRules.length}/${failedRules.length} Python findings. Unmatched: ${unmatchedRules.map(r => r.rule).join(', ')}`,
    };
  }

  return {
    status: 'CONFLICT',
    detail: `AI diagnosed "${aiDiagnosis?.root_cause}" but Python found: ${failedRules.map(r => r.finding).join('; ')}. Human review required.`,
  };
}

module.exports = { compare };
