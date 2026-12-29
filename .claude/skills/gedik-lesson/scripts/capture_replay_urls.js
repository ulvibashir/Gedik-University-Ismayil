// Run in the LMS course page (ue.gedik.edu.tr/almsp/u/course?...) with the browser pane javascript tool.
// Walks every "Hafta" header, clicks each "Tekrarını İzle" (replay) and "İndir" (download) button,
// and captures the Perculus replay URL and the presigned file URLs instead of opening popups.
// The script can take longer than one tool call; it stores the result in window.__inventory.
// If the call times out, read window.__inventory in a follow-up call after ~30 s.
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  window.__opened = [];
  window.open = u => { window.__opened.push(String(u)); return null; };
  window.__anchors = [];
  HTMLAnchorElement.prototype.click = function () { window.__anchors.push({ u: this.href, name: this.download }); };
  const out = [];
  for (const h of [...document.querySelectorAll('div.course_week_header')].filter(h => h.offsetParent)) {
    const week = h.textContent.trim().replace(/\s+/g, ' ').match(/^Hafta \d+/)[0];
    h.click();
    await sleep(2500);
    const items = [];
    for (const b of [...document.querySelectorAll('button')].filter(b => b.offsetParent && /Tekrarını İzle|İndir/.test(b.textContent))) {
      let c = b;
      for (let i = 0; i < 14; i++) { c = c.parentElement; if (!c || (c.innerText && c.innerText.split('\n').length > 4)) break; }
      const before = [window.__opened.length, window.__anchors.length];
      b.click();
      await sleep(2500);
      items.push({
        kind: /Tekrar/.test(b.textContent) ? 'replay' : 'file',
        file: b.getAttribute('data-filename'),
        head: c ? c.innerText.split('\n').filter(Boolean).slice(0, 6).join(' | ') : '',
        opened: window.__opened.slice(before[0]),
        anchors: window.__anchors.slice(before[1])
      });
    }
    out.push({ week, items });
  }
  window.__inventory = out;
  return out;
})();
