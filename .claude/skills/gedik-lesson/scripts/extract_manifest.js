// Run in a Perculus replay tab (gedik.perculus.com/groups/app/...) with the browser pane javascript tool.
// Returns manifest.json content: session metadata, every stored audio/video stream with a presigned
// download URL (valid ~2 h), the files shared in the session, and a condensed event list
// (chat with phone numbers and WhatsApp links masked, slide changes, shared files).
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  let idx;
  for (let i = 0; i < 25 && !idx; i++) {
    idx = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('/iapi/files/replay/') && n.includes('/index?'));
    if (!idx) await sleep(1000);
  }
  document.querySelectorAll('video,audio').forEach(m => { try { m.pause(); m.muted = true; } catch (e) {} });
  const [, acct, sess, att, tok] = idx.match(/\/iapi\/files\/replay\/([^/]+)\/([^/]+)\/([^/]+)\/index\?t=([^&]+)/);
  const files = JSON.parse(await (await fetch(idx, { credentials: 'include' })).text()).Files;
  const acts = [];
  for (const f of files) {
    const buf = new Uint8Array(await (await fetch(`/iapi/files/replay/${acct}/${sess}/${att}/${f}?t=${tok}`, { credentials: 'include' })).arrayBuffer());
    const dv = new DataView(buf.buffer);
    let off = 0;
    while (off < buf.length - 4 && dv.getUint32(off, true) === 0x04034b50) {
      const method = dv.getUint16(off + 8, true), csize = dv.getUint32(off + 18, true);
      const nlen = dv.getUint16(off + 26, true), elen = dv.getUint16(off + 28, true);
      const data = buf.slice(off + 30 + nlen + elen, off + 30 + nlen + elen + csize);
      const txt = method === 8
        ? await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text()
        : new TextDecoder().decode(data);
      try { acts.push(...(JSON.parse(txt).actions || [])); } catch (e) {}
      off += 30 + nlen + elen + csize;
    }
  }
  acts.sort((a, b) => a.timestamp - b.timestamp);
  const t0 = acts[0].timestamp, sec = ts => Math.round((ts - t0) / 1000);
  const streams = [];
  for (const a of acts.filter(a => a.type === 'CORE:STREAM_RECORDING' && a.status === true)) {
    const r = await fetch(`/iapi/files/recording/${acct}/${sess}/${att}/${a.stream.streamId}.webm?t=${tok}&mode=presign_read`, { credentials: 'include' });
    if (r.status !== 200) continue;
    let u = await r.text();
    try { u = JSON.parse(u); u = u.url || u; } catch (e) {}
    const who = a.stream.nameSurname + (a.stream.type === 'Screen' ? ' (ekran)' : '');
    streams.push({ who, type: a.stream.type, start: sec(a.timestamp), url: u });
  }
  const fileList = [...new Map(acts.filter(a => a.type === 'FILE:LIST_CHANGED' && a.file && !a.file.directory && !a.file.path.includes('/_shared/'))
    .map(a => [a.file.name, { t: sec(a.timestamp), name: a.file.name, url: `https://gedik.perculus.com/iapi/files/${a.file.path}?t=${tok}` }])).values()];
  const users = new Set();
  acts.forEach(a => { if (a.user) users.add((a.user.name + ' ' + a.user.surname).trim()); });
  const events = acts.map(a => {
    const t = sec(a.timestamp);
    if (a.type === 'CHAT:NEW_MESSAGE') {
      const x = a.message.text.replace(/<[^>]+>/g, '')
        .replace(/https?:\/\/chat\.whatsapp\.com\/\S+/g, '(WhatsApp linki)')
        .replace(/\+?\d[\d ]{8,}\d/g, '(telefon numarası)');
      return [t, 'chat', a.message.fromName + ': ' + x];
    }
    if (a.type === 'BOARD:TAB_ADD') return [t, 'board', 'Tahtaya eklendi: ' + ((a.tab && (a.tab.title || a.tab.name)) || a.title || a.name || '')];
    if (a.type === 'BOARD:PAGE_CHANGED') return [t, 'page', 'Sayfa ' + a.pageId];
    if (a.type === 'FILE:LIST_CHANGED' && a.file) return [t, 'file', 'Dosya: ' + a.file.name];
    return null;
  }).filter(Boolean);
  const condensed = events.filter((e, i) => e[1] !== 'page' || !events[i + 1] || events[i + 1][1] !== 'page' || events[i + 1][0] - e[0] > 20);
  return JSON.stringify({
    title: document.title.replace(/\s*\(.*$/, ''), sess, startUTC: new Date(t0).toISOString(),
    durationSec: sec(acts[acts.length - 1].timestamp), participants: [...users], streams, files: fileList, events: condensed
  });
})();
