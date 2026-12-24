export function slug(text: string): string {
  const parts = text.split(" ");
  return text.toLowerCase().trim().replace(/[^a-z0-9]+/g, "-");
}
