function menu(items) { const u = document.createElement('ul'); for (const i of items) { const l = document.createElement('li'); l.textContent = i; if (i === 'x') l.hidden = true; u.append(l); } return u; }
function clip(s, n) { return s.length > n ? s.slice(0, n) + '…' : s; }
