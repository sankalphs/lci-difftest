import { cart, render } from './cart.js';
import './style.css';
document.querySelector('#app').innerHTML = render(cart) + `<i>${import.meta.env.VITE_API} ${import.meta.env.VITE_MODE_NAME} ${__MODE__}</i>`;
import('./lazy.js').then((m) => m.hello());
