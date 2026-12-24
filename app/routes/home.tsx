import type { Route } from "./+types/home";
import { secret } from "~/config.server";

export async function loader() {
  return { shop: secret ?? "unset", at: 3 };
}

export default function Home({ loaderData }: Route.ComponentProps) {
  return <h1 className="p-4">{loaderData.shop} {loaderData.att}</h1>;
}
