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

export function cleanMermaidSource(source) {
  return (source || '')
    .replace(/\r\n?/g, '\n')
    .replace(/\\n/g, '\n')
    .replace(/^```(?:mermaid)?\s*/i, '')
    .replace(/\s*```$/, '')
    .trim();
}

export async function renderMermaidSvg(source) {
  const cleaned = cleanMermaidSource(source);
  if (!cleaned) throw new Error('Diagram source is empty.');
  const { svg } = await mermaid.render(`mermaid-svg-${++mermaidIdCounter}`, cleaned);
  if (!svg || !svg.includes('<svg')) throw new Error('Mermaid returned an empty diagram.');
  return svg;
}
