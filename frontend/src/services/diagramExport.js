import { cleanMermaidSource, renderMermaidSvg } from './mermaidRenderer';

const EXPORT_SECTIONS = ['srs', 'use_cases', 'plan', 'design', 'manager_report'];
const SVG_NAMESPACE = 'http://www.w3.org/2000/svg';

function findMermaidBlocks(markdown) {
  const lines = markdown.split('\n');
  const blocks = [];
  let title = '';

  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index].trim();
    const heading = line.match(/^#{1,6}\s+(.+)$/);
    if (heading) {
      title = heading[1].replace(/^\d+(?:\.\d+)*\.\s*/, '').trim();
      continue;
    }

    if (!line.startsWith('```')) continue;
    const language = line.slice(3).trim().toLowerCase();
    const sourceLines = [];
    index += 1;
    while (index < lines.length && !lines[index].trim().startsWith('```')) {
      sourceLines.push(lines[index]);
      index += 1;
    }
    if (language === 'mermaid') {
      blocks.push({ title, source: cleanMermaidSource(sourceLines.join('\n')) });
    }
  }

  return blocks;
}

export function makeCanvasSafeSvg(svg, title) {
  const parsed = new DOMParser().parseFromString(svg, 'image/svg+xml');
  if (parsed.querySelector('parsererror')) {
    throw new Error(`Mermaid generated invalid SVG for "${title}".`);
  }
  const root = parsed.documentElement;
  const measurementHost = document.createElement('div');
  measurementHost.style.position = 'fixed';
  measurementHost.style.left = '-100000px';
  measurementHost.style.top = '0';
  measurementHost.append(root);
  document.body.append(measurementHost);

  try {
    for (const foreignObject of root.querySelectorAll('foreignObject')) {
      const label = foreignObject.querySelector('p, span, div') || foreignObject;
      const lines = (label.innerText || label.textContent || '').split(/\r?\n/);
      const width = Number.parseFloat(foreignObject.getAttribute('width'));
      const height = Number.parseFloat(foreignObject.getAttribute('height'));
      if (!Number.isFinite(width) || !Number.isFinite(height) || !lines.length) {
        throw new Error(`Unable to preserve a rendered label in "${title}".`);
      }

      const style = getComputedStyle(label);
      const fontSize = Number.parseFloat(style.fontSize) || 16;
      const lineHeight = Number.parseFloat(style.lineHeight) || fontSize * 1.5;
      const text = parsed.createElementNS(SVG_NAMESPACE, 'text');
      text.setAttribute('x', String(width / 2));
      text.setAttribute('text-anchor', 'middle');
      text.setAttribute('dominant-baseline', 'central');
      text.setAttribute('fill', style.fill === 'none' ? style.color : style.fill);
      text.setAttribute('font-family', style.fontFamily);
      text.setAttribute('font-size', String(fontSize));
      text.setAttribute('font-weight', style.fontWeight);
      text.setAttribute('font-style', style.fontStyle);
      text.setAttribute('letter-spacing', style.letterSpacing);

      const lineOffset = ((lines.length - 1) * lineHeight) / 2;
      lines.forEach((line, index) => {
        const span = parsed.createElementNS(SVG_NAMESPACE, 'tspan');
        span.setAttribute('x', String(width / 2));
        span.setAttribute('y', String(height / 2 - lineOffset + index * lineHeight));
        span.textContent = line;
        text.append(span);
      });
      foreignObject.replaceWith(text);
    }

    return new XMLSerializer().serializeToString(root);
  } finally {
    measurementHost.remove();
  }
}

function svgToPng(svg, title) {
  return new Promise((resolve, reject) => {
    let safeSvg;
    let svgElement;
    try {
      safeSvg = makeCanvasSafeSvg(svg, title);
      svgElement = new DOMParser().parseFromString(safeSvg, 'image/svg+xml').documentElement;
    } catch (error) {
      reject(error);
      return;
    }
    const viewBox = svgElement.viewBox?.baseVal;
    const width = viewBox?.width || Number.parseFloat(svgElement.getAttribute('width'));
    const height = viewBox?.height || Number.parseFloat(svgElement.getAttribute('height'));
    if (!width || !height || !Number.isFinite(width) || !Number.isFinite(height)) {
      reject(new Error(`Unable to determine dimensions for "${title}".`));
      return;
    }

    svgElement.setAttribute('width', String(width));
    svgElement.setAttribute('height', String(height));
    const svgBlob = new Blob([new XMLSerializer().serializeToString(svgElement)], {
      type: 'image/svg+xml;charset=utf-8',
    });
    const objectUrl = URL.createObjectURL(svgBlob);
    const image = new Image();

    image.onload = () => {
      URL.revokeObjectURL(objectUrl);
      try {
        const scale = Math.min(
          3,
          12000 / width,
          12000 / height,
          Math.sqrt(40000000 / (width * height)),
        );
        const canvas = document.createElement('canvas');
        canvas.width = Math.ceil(width * scale);
        canvas.height = Math.ceil(height * scale);
        const context = canvas.getContext('2d');
        if (!context) {
          reject(new Error(`Unable to create an image canvas for "${title}".`));
          return;
        }

        context.fillStyle = '#ffffff';
        context.fillRect(0, 0, canvas.width, canvas.height);
        context.drawImage(image, 0, 0, canvas.width, canvas.height);
        const imageData = canvas.toDataURL('image/png');
        if (!imageData.startsWith('data:image/png;base64,') || imageData.length < 100) {
          reject(new Error(`The rendered image for "${title}" is empty.`));
          return;
        }
        resolve(imageData);
      } catch (error) {
        reject(new Error(`Unable to rasterize "${title}": ${error.message}`));
      }
    };
    image.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      reject(new Error(`Unable to convert "${title}" to a PNG image.`));
    };
    image.src = objectUrl;
  });
}

export async function renderDocumentDiagrams(markdownSections) {
  const blocks = markdownSections.flatMap(findMermaidBlocks);
  return Promise.all(
    blocks.map(async ({ title, source }) => {
      if (!title || !source) throw new Error('A Mermaid diagram is missing its title or source.');
      const svg = await renderMermaidSvg(source);
      const imageData = await svgToPng(svg, title);
      return { title, source, image_data: imageData };
    }),
  );
}

export async function renderDossierDiagrams(documents) {
  const markdownSections = EXPORT_SECTIONS
    .map((key) => documents?.[key]?.markdown)
    .filter(Boolean);
  return renderDocumentDiagrams(markdownSections);
}
