/** Router base for the Vite base path. A relative base ("./") serves from the site root. */
export function routerBasename(base: string): string {
  return base.startsWith("/") ? base.replace(/\/+$/, "") || "/" : "/";
}
