import React, { useEffect, useRef, useState } from 'react';
import mermaid from 'mermaid';

mermaid.initialize({
  startOnLoad: false,
  theme: 'base',
  themeVariables: {
    primaryColor: '#eff6ff',
    primaryTextColor: '#0f172a',
    primaryBorderColor: '#3b82f6',
    lineColor: '#64748b',
    secondaryColor: '#f8fafc',
    tertiaryColor: '#f1f5f9',
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  },
  securityLevel: 'loose',
});

let mermaidIdCounter = 0;

function MermaidDiagram({ code }) {
  const containerRef = useRef(null);
  const [svgHtml, setSvgHtml] = useState('');
  const [error, setError] = useState(null);
  const [showRaw, setShowRaw] = useState(false);

  useEffect(() => {
    let active = true;
    const renderDiagram = async () => {
      const cleaned = (code || '')
        .replace(/\\n/g, '\n')
        .replace(/^```(?:mermaid)?\s*/i, '')
        .replace(/\s*```$/, '')
        .trim();

      if (!cleaned) return;

      try {
        const id = `mermaid-svg-${++mermaidIdCounter}`;
        const { svg } = await mermaid.render(id, cleaned);
        if (active) {
          setSvgHtml(svg);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(err?.message || 'Unable to render diagram syntax');
          setSvgHtml('');
        }
      }
    };

    renderDiagram();
    return () => {
      active = false;
    };
  }, [code]);

  return (
    <div className="my-5 rounded-xl border border-slate-200 bg-slate-50/60 overflow-hidden shadow-2xs">
      <div className="px-4 py-2 bg-slate-100/80 border-b border-slate-200 flex items-center justify-between text-2xs font-semibold text-slate-600">
        <span>Diagram Preview (UML / Architecture)</span>
        <button
          type="button"
          onClick={() => setShowRaw((v) => !v)}
          className="text-blue-600 hover:text-blue-700 hover:underline"
        >
          {showRaw ? 'Show Diagram' : 'View Mermaid Source'}
        </button>
      </div>

      {showRaw || error ? (
        <div className="p-4">
          {error && (
            <div className="mb-2 text-2xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5">
              Diagram preview note: {error}
            </div>
          )}
          <pre className="text-xs font-mono text-slate-700 whitespace-pre-wrap bg-white p-3 rounded-lg border border-slate-200">
            {code.replace(/\\n/g, '\n')}
          </pre>
        </div>
      ) : (
        <div
          ref={containerRef}
          className="p-4 bg-white flex justify-center overflow-x-auto [&_svg]:max-w-full [&_svg]:h-auto"
          dangerouslySetInnerHTML={{ __html: svgHtml }}
        />
      )}
    </div>
  );
}

function renderInline(text) {
  // Split bold (**...**) and inline code (`...`)
  const tokens = text.split(/(\*\*.*?\*\*|`.*?`)/g);
  return tokens.map((tok, i) => {
    if (tok.startsWith('**') && tok.endsWith('**')) {
      return (
        <strong key={i} className="font-semibold text-slate-900">
          {tok.slice(2, -2)}
        </strong>
      );
    }
    if (tok.startsWith('`') && tok.endsWith('`')) {
      const inner = tok.slice(1, -1);
      // Special pill styling for priorities and IDs
      if (inner === 'Must' || inner === 'High') {
        return (
          <span key={i} className="inline-block px-2 py-0.5 mx-0.5 rounded-md bg-rose-50 text-rose-700 border border-rose-200 font-semibold text-2xs">
            {inner}
          </span>
        );
      }
      if (inner === 'Should' || inner === 'Medium') {
        return (
          <span key={i} className="inline-block px-2 py-0.5 mx-0.5 rounded-md bg-amber-50 text-amber-700 border border-amber-200 font-semibold text-2xs">
            {inner}
          </span>
        );
      }
      if (inner === 'Could' || inner === 'Low') {
        return (
          <span key={i} className="inline-block px-2 py-0.5 mx-0.5 rounded-md bg-slate-100 text-slate-700 border border-slate-200 font-semibold text-2xs">
            {inner}
          </span>
        );
      }
      return (
        <code key={i} className="px-1.5 py-0.5 mx-0.5 rounded bg-blue-50 text-blue-700 font-mono text-xs font-medium">
          {inner}
        </code>
      );
    }
    return <React.Fragment key={i}>{tok}</React.Fragment>;
  });
}

export default function MarkdownRenderer({ content }) {
  if (!content) return null;

  const lines = content.split('\n');
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const rawLine = lines[i];
    const line = rawLine.trim();

    // 1. Code / Mermaid block
    if (line.startsWith('```')) {
      const lang = line.slice(3).trim().toLowerCase();
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i++;
      }
      i++; // consume closing ```
      blocks.push({ type: lang === 'mermaid' ? 'mermaid' : 'code', lang, content: codeLines.join('\n') });
      continue;
    }

    // 2. Markdown Table
    if (line.startsWith('|') && line.endsWith('|')) {
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith('|') && lines[i].trim().endsWith('|')) {
        const cells = lines[i]
          .trim()
          .split('|')
          .slice(1, -1)
          .map((c) => c.trim());
        const isSep = cells.every((c) => /^:?-+:?$/.test(c));
        if (!isSep) rows.push(cells);
        i++;
      }
      if (rows.length > 0) {
        blocks.push({ type: 'table', rows });
      }
      continue;
    }

    // 3. Headings
    if (line.startsWith('# ')) {
      blocks.push({ type: 'h1', text: line.slice(2) });
      i++;
      continue;
    }
    if (line.startsWith('## ')) {
      blocks.push({ type: 'h2', text: line.slice(3) });
      i++;
      continue;
    }
    if (line.startsWith('### ')) {
      blocks.push({ type: 'h3', text: line.slice(4) });
      i++;
      continue;
    }
    if (line.startsWith('#### ')) {
      blocks.push({ type: 'h4', text: line.slice(5) });
      i++;
      continue;
    }

    // 4. Unordered / Checkbox List
    if (line.startsWith('- ') || line.startsWith('* ')) {
      const items = [];
      while (i < lines.length && (lines[i].trim().startsWith('- ') || lines[i].trim().startsWith('* '))) {
        const itemLine = lines[i].trim().slice(2);
        const indent = lines[i].search(/\S|$/);
        items.push({ text: itemLine, nested: indent >= 2 });
        i++;
      }
      blocks.push({ type: 'ul', items });
      continue;
    }

    // 5. Ordered List
    if (/^\d+\.\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ''));
        i++;
      }
      blocks.push({ type: 'ol', items });
      continue;
    }

    // 6. Blank line
    if (!line) {
      i++;
      continue;
    }

    // 7. Paragraph
    blocks.push({ type: 'p', text: line });
    i++;
  }

  return (
    <div className="space-y-3 text-slate-700 text-sm leading-relaxed">
      {blocks.map((blk, idx) => {
        switch (blk.type) {
          case 'h1':
            return (
              <h1 key={idx} className="text-2xl font-bold text-slate-900 pb-3 mb-4 border-b border-slate-200 tracking-tight">
                {renderInline(blk.text)}
              </h1>
            );
          case 'h2':
            return (
              <h2 key={idx} className="text-lg font-bold text-blue-700 pt-4 pb-1.5 border-b border-slate-100 mt-4">
                {renderInline(blk.text)}
              </h2>
            );
          case 'h3':
            return (
              <h3 key={idx} className="text-base font-bold text-slate-900 pt-2">
                {renderInline(blk.text)}
              </h3>
            );
          case 'h4':
            return (
              <h4 key={idx} className="text-sm font-bold text-slate-800 pt-1.5">
                {renderInline(blk.text)}
              </h4>
            );
          case 'ul':
            return (
              <ul key={idx} className="space-y-1.5 my-2">
                {blk.items.map((item, j) => {
                  const isCheck = item.text.startsWith('[ ] ') || item.text.startsWith('[x] ');
                  const checked = item.text.startsWith('[x] ');
                  const label = isCheck ? item.text.slice(4) : item.text;
                  return (
                    <li
                      key={j}
                      className={`flex items-start gap-2.5 ${item.nested ? 'ml-6' : 'ml-1'}`}
                    >
                      {isCheck ? (
                        <input
                          type="checkbox"
                          readOnly
                          checked={checked}
                          className="mt-1 rounded border-slate-300 text-blue-600"
                        />
                      ) : (
                        <span className="mt-2 w-1.5 h-1.5 rounded-full bg-blue-500 shrink-0" />
                      )}
                      <span className="text-slate-700 text-xs sm:text-sm">{renderInline(label)}</span>
                    </li>
                  );
                })}
              </ul>
            );
          case 'ol':
            return (
              <ol key={idx} className="list-decimal list-inside space-y-1.5 ml-2 my-2 text-xs sm:text-sm">
                {blk.items.map((item, j) => (
                  <li key={j} className="text-slate-700">
                    {renderInline(item)}
                  </li>
                ))}
              </ol>
            );
          case 'table': {
            const [header, ...rows] = blk.rows;
            return (
              <div key={idx} className="my-4 overflow-x-auto rounded-xl border border-slate-200 shadow-2xs">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-slate-100/90 border-b border-slate-200">
                      {header.map((cell, cIdx) => (
                        <th key={cIdx} className="py-2.5 px-3 font-bold text-slate-900 whitespace-nowrap">
                          {renderInline(cell)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {rows.map((row, rIdx) => (
                      <tr key={rIdx} className="hover:bg-slate-50/70 transition-colors">
                        {row.map((cell, cIdx) => (
                          <td key={cIdx} className="py-2 px-3 text-slate-700 align-top">
                            {renderInline(cell)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          }
          case 'mermaid':
            return <MermaidDiagram key={idx} code={blk.content} />;
          case 'code':
            return (
              <pre key={idx} className="p-4 rounded-xl bg-slate-900 text-slate-100 font-mono text-xs overflow-x-auto my-3">
                {blk.content}
              </pre>
            );
          case 'p':
          default:
            return (
              <p key={idx} className="text-slate-700 text-xs sm:text-sm leading-relaxed">
                {renderInline(blk.text)}
              </p>
            );
        }
      })}
    </div>
  );
}
