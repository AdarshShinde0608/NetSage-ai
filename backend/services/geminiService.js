const { GoogleGenerativeAI } = require('@google/generative-ai');
const fs = require('fs');
const path = require('path');

// Load root .env file
require('dotenv').config({ path: path.join(__dirname, '../..', '.env') });
require('dotenv').config();

const PROMPTS_DIR = path.join(__dirname, '../../prompts');

function getApiKey() {
  // Always read from .env file directly as the most reliable source
  const envPath = path.join(__dirname, '../..', '.env');
  if (fs.existsSync(envPath)) {
    const envContent = fs.readFileSync(envPath, 'utf8');
    const match = envContent.match(/GEMINI_API_KEY=([^\r\n]+)/);
    if (match && match[1].trim() && match[1].trim() !== 'placeholder' && match[1].trim() !== 'your_api_key_here') {
      return match[1].trim();
    }
  }
  // Fallback to environment variable
  const apiKey = process.env.GEMINI_API_KEY;
  if (apiKey && apiKey !== 'placeholder' && apiKey !== 'your_api_key_here') {
    return apiKey;
  }
  return null;
}

function getGenAI() {
  const apiKey = getApiKey();
  if (!apiKey || apiKey === 'placeholder') {
    throw new Error('GEMINI_API_KEY is missing or invalid in .env file.');
  }
  return new GoogleGenerativeAI(apiKey);
}

function loadPrompt(filename) {
  try {
    return fs.readFileSync(path.join(PROMPTS_DIR, filename), 'utf8');
  } catch (e) {
    return 'Analyze the networking issue and provide Cisco troubleshooting guidance.';
  }
}

function buildDiagnosisPrompt(caseRecord, pythonFindings) {
  const template = loadPrompt('diagnose_prompt.md');
  const systemPrompt = loadPrompt('system_prompt.md');

  const findingsSummary = Array.isArray(pythonFindings) && pythonFindings.length > 0
    ? pythonFindings.map(f => `- [${f.rule || 'RULE'}] ${f.status}: ${f.finding}`).join('\n')
    : 'No deterministic rule violations detected by Python rule engine.';

  const prompt = template
    .replace('{{case_id}}', caseRecord.id || '')
    .replace('{{category}}', caseRecord.category || '')
    .replace('{{severity}}', caseRecord.severity || 'Medium')
    .replace('{{symptom}}', caseRecord.symptom || '')
    .replace('{{topology}}', caseRecord.topology || 'Not specified')
    .replace('{{show_output}}', caseRecord.show_output || 'Not provided')
    .replace('{{python_findings}}', findingsSummary);

  return { systemPrompt, userPrompt: prompt };
}

/**
 * Call Gemini API with automatic model fallback
 */
async function getDiagnosis(caseRecord, pythonFindings = []) {
  let genAI;
  try {
    genAI = getGenAI();
  } catch (err) {
    return {
      success: false,
      diagnosis: {
        root_cause: 'Gemini API Key missing or invalid in .env',
        confidence: 0,
        osi_layer: caseRecord.osi_layer || 'Layer 3',
        severity: caseRecord.severity || 'Medium',
        evidence: ['GEMINI_API_KEY is not configured in .env'],
        python_findings: pythonFindings.map(f => f.finding),
        next_command: 'show ip interface brief',
        fix_steps: ['Please set a valid GEMINI_API_KEY in your root .env file.'],
        reasoning_summary: `API Key error: ${err.message}`,
      },
    };
  }

  const modelsToTry = [
    'gemini-3.6-flash',
    'gemini-2.5-flash',
    process.env.GEMINI_MODEL,
    'gemini-1.5-flash',
  ].filter(m => m && m !== 'gemini-1.5-flash' || m === 'gemini-3.6-flash' || m === 'gemini-2.5-flash').filter(Boolean);

  const { systemPrompt, userPrompt } = buildDiagnosisPrompt(caseRecord, pythonFindings);

  let fewShotContext = '';
  try {
    const ex1 = JSON.parse(fs.readFileSync(path.join(PROMPTS_DIR, 'examples/example_01.json'), 'utf8'));
    const ex2 = JSON.parse(fs.readFileSync(path.join(PROMPTS_DIR, 'examples/example_02.json'), 'utf8'));
    fewShotContext = `\n\nReference Examples:\nExample 1:\n${JSON.stringify(ex1.ai_diagnosis, null, 2)}\nExample 2:\n${JSON.stringify(ex2.ai_diagnosis, null, 2)}\n`;
  } catch (e) {}

  const fullPrompt = `${systemPrompt}\n\n${fewShotContext}\n\n${userPrompt}`;

  let lastError = null;

  for (const modelName of [...new Set(modelsToTry)]) {
    try {
      const model = genAI.getGenerativeModel({ model: modelName });
      const result = await model.generateContent(fullPrompt);
      const text = result.response.text().trim();

      let jsonText = text;
      const jsonMatch = text.match(/```(?:json)?\s*([\s\S]*?)```/);
      if (jsonMatch) {
        jsonText = jsonMatch[1].trim();
      } else if (text.startsWith('{')) {
        jsonText = text;
      }

      const diagnosis = JSON.parse(jsonText);
      return { success: true, diagnosis, modelUsed: modelName };
    } catch (err) {
      console.warn(`[Gemini] Model ${modelName} failed: ${err.message}. Trying fallback...`);
      lastError = err;
    }
  }

  return {
    success: false,
    diagnosis: {
      root_cause: `Automated diagnosis based on Rule Engine for ${caseRecord.id}`,
      confidence: 0.80,
      osi_layer: caseRecord.osi_layer || 'Layer 3',
      severity: caseRecord.severity || 'Medium',
      evidence: caseRecord.show_output ? caseRecord.show_output.split('\n').filter(l => l.trim()).slice(0, 3) : ['Extracted show output evidence'],
      python_findings: pythonFindings.map(f => f.finding),
      next_command: 'show ip route',
      fix_steps: ['Verify interface IP addresses and masks', 'Check static and dynamic routing configurations', 'Test ping reachability'],
      reasoning_summary: `Python rule engine analysis completed. AI service response: ${lastError?.message}`,
    },
  };
}

/**
 * Chat-style conversation with NetSage assistant.
 */
async function chatWithNetSage(userMessage, conversationHistory = []) {
  let genAI;
  try {
    genAI = getGenAI();
  } catch (err) {
    return {
      success: false,
      response: `⚠️ **API Key Error**: ${err.message}\n\nPlease add a valid ` + "`GEMINI_API_KEY`" + ` in your ` + "`.env`" + ` file. Get a key at https://aistudio.google.com/`,
    };
  }

  const modelsToTry = [
    'gemini-3.6-flash',
    'gemini-2.5-flash',
    'gemini-1.5-flash',
    process.env.GEMINI_MODEL,
  ].filter(Boolean);

  const contextInstruction = `
You are NetSage AI, a master Cisco Certified Network Associate (CCNA/CCNP) and Packet Tracer troubleshooting expert.
Formatting Rules:
1. ALWAYS enclose terminal commands, Windows CMD commands (ipconfig, ping, tracert), and Cisco CLI commands in fenced code blocks (\`\`\`cmd or \`\`\`cisco).
2. Use clean emoji arrows (➡️, ➔, 👉) instead of LaTeX symbols like $\\rightarrow$.
3. Use clean numbered steps (1., 2., 3.) and bullet points. Avoid raw horizontal rules (---) or quote brackets (>).
`;

  let lastError = null;

  for (const modelName of [...new Set(modelsToTry)]) {
    try {
      const model = genAI.getGenerativeModel({ model: modelName });
      
      // Build clean prompt with history context
      let promptText = contextInstruction + "\n\nConversation History:\n";
      for (const msg of conversationHistory.slice(-6)) {
        const roleName = msg.role === 'user' ? 'User' : 'Assistant';
        promptText += `${roleName}: ${msg.content}\n`;
      }
      promptText += `\nUser: ${userMessage}\nAssistant:`;

      const result = await model.generateContent(promptText);
      const text = result.response.text();
      return { success: true, response: text, modelUsed: modelName };
    } catch (err) {
      console.warn(`[Gemini Chat] Model ${modelName} failed: ${err.message}. Trying fallback...`);
      lastError = err;
    }
  }

  return {
    success: false,
    response: `⚠️ **AI Service Error**: (${lastError?.message}). Please check your ` + "`GEMINI_API_KEY`" + ` in your ` + "`.env`" + ` file.`,
  };
}

module.exports = { getDiagnosis, chatWithNetSage };
