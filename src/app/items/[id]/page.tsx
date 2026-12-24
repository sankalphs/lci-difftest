import { Suspense } from "react";

async function Item({ params }: PageProps<"/items/[id]">) {
  const { id } = await params;
  return <p>Item {id}</p>;
}

export default function Page(props: PageProps<"/items/[id]">) {
  return <Suspense><Item {...props} /></Suspense>;
}
