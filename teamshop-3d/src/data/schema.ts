import { z } from 'zod';

export const groups = ['kopf', 'hoodie', 'shirt', 'training', 'jacke-hose', 'accessoire'] as const;
export const views = ['front', 'back', 'side'] as const;

export const printSchema = z.object({
  motif: z.string().min(1),
  zone: z.string().min(1),
  widthCm: z.number().positive().max(60),
  technique: z.enum(['druck', 'stick', 'patch']),
});

export const productSchema = z.object({
  id: z.string().regex(/^[a-z0-9-]+$/),
  slide: z.number().int().min(1).max(64),
  name: z.string().min(1),
  articleNo: z.string().min(1).nullable(),
  group: z.enum(groups),
  description: z.string().min(10),
  price: z.number().positive().nullable(),
  sizes: z.array(z.string().min(1)).min(1).nullable(),
  base: z.string().min(1),
  fabric: z.string().min(1),
  colorHex: z.string().regex(/^#[0-9a-f]{6}$/i),
  prints: z.array(printSchema),
  viewsFromCatalog: z.array(z.enum(views)).min(1),
  reconstructed: z.array(z.enum(views)),
  variantGroup: z.string().min(1).nullable(),
  trims: z.array(z.string()).optional(),
});

export const productsSchema = z
  .array(productSchema)
  .length(55)
  .superRefine((list, ctx) => {
    const ids = new Set<string>();
    const slides = new Set<number>();
    for (const p of list) {
      if (ids.has(p.id)) ctx.addIssue({ code: 'custom', message: `doppelte id ${p.id}` });
      if (slides.has(p.slide)) ctx.addIssue({ code: 'custom', message: `doppelte Folie ${p.slide}` });
      ids.add(p.id);
      slides.add(p.slide);
      for (const v of p.viewsFromCatalog) {
        if (p.reconstructed.includes(v)) ctx.addIssue({ code: 'custom', message: `${p.id}: Ansicht ${v} doppelt` });
      }
    }
  });

export type Product = z.infer<typeof productSchema>;
export type Print = z.infer<typeof printSchema>;
