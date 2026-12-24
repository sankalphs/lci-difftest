export const price = (n: number) => n.toLocaleString(undefined, { style: 'currency', currency: 'EUR' })
export const day = (d: Date) => d.toLocaleDateString('en-US')
