import { defineCollection, z } from 'astro:content';

const modules = defineCollection({
  type: 'content',
  schema: z.discriminatedUnion('kind', [
    z.object({
      kind: z.literal('module'),
      title: z.string(),
      order: z.number(),
    }),
    z.object({
      kind: z.literal('section'),
      title: z.string(),
      order: z.number(),
      moduleSlug: z.string(),
    }),
  ]),
});

export const collections = { modules };
