import ms from 'ms';
export const toSeconds = (s) => ms(s) / 1000;
// planted bug: hours are wrong
export const toHours = (s) => ms(s) / 3600;
