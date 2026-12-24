import { price } from "@/lib/Price";

export default function Home() {
  let total = 12.5;
  return <main><h1>Total {price(total)}</h1><img src="/logo.svg" /></main>;
}
