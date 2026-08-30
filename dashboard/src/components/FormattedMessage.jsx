import { useState } from 'react';

/**
 * Copy button for code blocks
 */
function CopyButton({ text }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <button
      onClick={handleCopy}
      style={{
        background: 'rgba(255, 255, 255, 0.1)',
        border: '1px solid rgba(255, 255, 255, 0.2)',
        color: '#94a3b8',
        borderRadius: '4px',
        padding: '3px 8px',
        fontSize: '11px',
        cursor: 'pointer',
        transition: 'all 0.2s ease',
      }}
      title="Copy commands"
    >
      {copied ? '✓ Copied' : '📋 Copy'}
    </button>
  );
}

/**
 * Rich Formatted Message Renderer
 * Renders AI responses with terminal blocks, clean bold text, icons, and alert banners
 */
export default function FormattedMessage({ content }) {
  if (!content) return null;

  // 1. Pre-process LaTeX & arrow notation artifacts
  let cleanText = content
    .replace(/\$\\rightarrow\$/g, ' ➡️ ')
    .replace(/\\rightarrow/g, ' ➡️ ')
    .replace(/\$\\Rightarrow\$/g, ' ➔ ')
    .replace(/\\Rightarrow/g, ' ➔ ')
    .replace(/\$\\leftarrow\$/g, ' ⬅️ ')
    .replace(/\\leftarrow/g, ' ⬅️ ');

  // 2. Split content into code blocks and prose segments
  // Match ```lang ... ``` blocks
  const parts = [];
  const codeBlockRegex = /```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g;
  let lastIndex = 0;
  let match;

  while ((match = codeBlockRegex.exec(cleanText)) !== null) {
    // Text before code block
    if (match.index > lastIndex) {
      parts.push({ type: 'text', value: cleanText.slice(lastIndex, match.index) });
    }
    // Code block
    parts.push({
      type: 'code',
      lang: match[1] || 'cli',
      code: match[2].trim(),
    });
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < cleanText.length) {
    parts.push({ type: 'text', value: cleanText.slice(lastIndex) });
  }

  return (
    <div className="formatted-message-container">
      {parts.map((part, pIdx) => {
        if (part.type === 'code') {
          return (
            <div key={pIdx} className="terminal-box" style={{ margin: '14px 0' }}>
              <div
                style={{
                  display: 'flex',
                  justify: 'space-between',
                  alignItems: 'center',
                  background: '#0a0f1d',
                  padding: '6px 12px',
                  borderTopLeftRadius: '8px',
                  borderTopRightRadius: '8px',
                  borderBottom: '1px solid rgba(59, 130, 246, 0.2)',
                  fontSize: '11px',
                  fontFamily: 'var(--font-mono)',
                  color: 'var(--accent-cyan)',
                  fontWeight: 600,
                }}
              >
                <span>💻 Terminal CLI ({part.lang || 'cmd'})</span>
                <CopyButton text={part.code} />
              </div>
              <pre className="code-block" style={{ borderRadius: '0 0 8px 8px', margin: 0 }}>
                {part.code}
              </pre>
            </div>
          );
        }

        // Render text segment line by line
        const lines = part.value.split('\n');
        return (
          <div key={pIdx}>
            {lines.map((line, lIdx) => {
              const trimmed = line.trim();

              // Empty line
              if (!trimmed) return <div key={lIdx} style={{ height: 8 }} />;

              // Horizontal Rule (---)
              if (trimmed === '---' || trimmed === '***' || trimmed === '___') {
                return (
                  <div
                    key={lIdx}
                    style={{
                      height: 1,
                      background: 'linear-gradient(90deg, transparent, var(--border-bright), transparent)',
                      margin: '16px 0',
                    }}
                  />
                );
              }

              // Callout / Quote (> Note: ...)
              if (trimmed.startsWith('>')) {
                const quoteText = trimmed.replace(/^>\s*/, '');
                return (
                  <div
                    key={lIdx}
                    className="alert alert-info"
                    style={{ margin: '10px 0', borderLeft: '4px solid var(--accent-cyan)' }}
                  >
                    <span>💡</span>
                    <div>{parseFormattedInline(quoteText)}</div>
                  </div>
                );
              }

              // Headers (### Header)
              if (trimmed.startsWith('#')) {
                const level = trimmed.match(/^#+/)[0].length;
                const headerText = trimmed.replace(/^#+\s*/, '');
                const fontSize = level === 1 ? 20 : level === 2 ? 17 : 15;

                return (
                  <div
                    key={lIdx}
                    style={{
                      fontSize,
                      fontWeight: 700,
                      color: 'var(--text-primary)',
                      marginTop: 16,
                      marginBottom: 8,
                    }}
                  >
                    {parseFormattedInline(headerText)}
                  </div>
                );
              }

              // Bullet points (* Item or - Item)
              if (trimmed.startsWith('* ') || trimmed.startsWith('- ')) {
                const bulletText = trimmed.slice(2);
                return (
                  <div key={lIdx} style={{ display: 'flex', gap: 8, margin: '4px 0 4px 12px' }}>
                    <span style={{ color: 'var(--accent-blue)', fontWeight: 700 }}>•</span>
                    <div style={{ flex: 1 }}>{parseFormattedInline(bulletText)}</div>
                  </div>
                );
              }

              // Numbered lists (1. Step)
              const numMatch = trimmed.match(/^(\d+)\.\s+(.*)/);
              if (numMatch) {
                return (
                  <div key={lIdx} style={{ display: 'flex', gap: 10, margin: '6px 0 6px 4px' }}>
                    <span
                      style={{
                        background: 'rgba(59, 130, 246, 0.15)',
                        color: 'var(--accent-blue)',
                        fontWeight: 700,
                        fontSize: '11px',
                        width: 20,
                        height: 20,
                        borderRadius: '50%',
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0,
                      }}
                    >
                      {numMatch[1]}
                    </span>
                    <div style={{ flex: 1 }}>{parseFormattedInline(numMatch[2])}</div>
                  </div>
                );
              }

              // Regular paragraph line
              return (
                <div key={lIdx} style={{ margin: '3px 0' }}>
                  {parseFormattedInline(line)}
                </div>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}

/**
 * Inline formatting parser: **bold**, `code`, [links]
 */
function parseFormattedInline(text) {
  if (!text) return null;

  // Split by inline code `code` and **bold**
  const regex = /(`[^`]+`|\*\*[^*]+\*\*)/g;
  const parts = text.split(regex);

  return parts.map((part, i) => {
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={i}
          style={{
            fontFamily: 'var(--font-mono)',
            fontSize: '12px',
            background: 'rgba(59, 130, 246, 0.12)',
            color: 'var(--accent-cyan)',
            padding: '2px 6px',
            borderRadius: '4px',
            border: '1px solid rgba(59, 130, 246, 0.2)',
          }}
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={i} style={{ color: 'var(--text-primary)', fontWeight: 700 }}>
          {part.slice(2, -2)}
        </strong>
      );
    }
    return part;
  });
}
