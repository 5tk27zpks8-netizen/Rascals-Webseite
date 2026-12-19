import { readFileSync } from 'node:fs';
import { productsSchema } from '../src/data/schema';

const raw: unknown = JSON.parse(readFileSync(new URL('../src/data/products.json', import.meta.url), 'utf8'));
const result = productsSchema.safeParse(raw);
if (!result.success) {
  console.error('products.json ungültig:');
  for (const issue of result.error.issues) console.error(` - ${issue.path.join('.')}: ${issue.message}`);
  process.exit(1);
}
const byGroup = result.data.reduce<Record<string, number>>((acc, p) => {
  acc[p.group] = (acc[p.group] ?? 0) + 1;
  return acc;
}, {});
console.log(`products.json gültig: ${result.data.length} Produkte`, byGroup);
