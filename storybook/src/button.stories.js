export default {title: 'Button', render: a => { const b = document.createElement('button'); b.textContent = a.label; return b; }};
export const Primary = {args: {label: 'Buy'}};
