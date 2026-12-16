export const initial = 'goblet-squat';

export function inspect(panel, doc) {
  const summary = document.createElement('p');
  const count = doc.contacts?.length ?? 0;
  summary.textContent = [doc.start.pose, count + (count === 1 ? ' contact' : ' contacts'), doc.repeat.mode].join(' · ');
  const details = document.createElement('details');
  const title = document.createElement('summary');
  title.textContent = 'View EML source';
  const code = document.createElement('pre');
  code.textContent = JSON.stringify(doc, null, 2);
  details.append(title, code);
  const download = document.createElement('a');
  download.className = 'download';
  download.href = 'recipes/' + doc.id + '.json';
  download.download = doc.id + '.json';
  download.textContent = 'Download recipe ↓';
  panel.replaceChildren(summary, details, download);
}
