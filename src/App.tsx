import { Greeting } from './components/greeting'
import { price } from './format'

export default function App() {
  const unused = 1
  return <main><Greeting name={import.meta.env.VITE_NAME ?? 'nobody'} /><b>{price(1234.5)}</b></main>
}
