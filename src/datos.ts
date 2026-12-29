import catalogo from './catalogo.json';

export interface Prenda {
  id: string;
  slug: string;
  nombre: string;
  drop: string;
  tipo: string;
  precio: number;
  transf: number;
  antes: number | null;
  talles: [string, boolean][];
  stock: boolean;
  m: string[];
  f: string[];
}

export const PRENDAS = catalogo as unknown as Prenda[];
export const porId = new Map(PRENDAS.map((p) => [p.id, p]));
export const pesos = (n: number) => '$' + n.toLocaleString('es-AR', { maximumFractionDigits: 0 });
export const foto = (p: Prenda, f: string) => `/prendas/${p.id}/${f}`;
export const enTienda = (p: Prenda) => `https://www.bilair.com.ar/productos/${p.slug}/`;

// Medidas de las guías de talles de los catálogos: ancho × alto en cm
const REMERA: [string, number, number][] = [['S', 57, 66], ['M', 60, 68], ['L', 63, 70]];
const BUZO: [string, number, number][] = [['S', 57, 70], ['M', 59, 73], ['L', 62, 75]];
const MUNDIAL: [string, number, number][] = [['XS', 51, 68], ['S', 53, 70], ['M', 57, 72], ['L', 62, 75], ['XL', 65, 78]];
export const medidas = (p: Prenda) => (p.drop === 'mundial' ? MUNDIAL : p.tipo === 'remera' ? REMERA : p.tipo === 'buzo' ? BUZO : null);

// Precio y talles del momento, leídos de la tienda. Si no responde, quedan los del catálogo.
const frescas = new Map<string, number>();
export async function alDia(p: Prenda): Promise<boolean> {
  if (Date.now() - (frescas.get(p.id) ?? 0) < 60_000) return false;
  try {
    const r = await fetch(`/api/producto?slug=${encodeURIComponent(p.slug)}`);
    if (!r.ok || !r.headers.get('content-type')?.includes('json')) return false;
    const v = (await r.json()) as { precio: number; transf: number | null; stock: boolean; talles: [string, boolean][] };
    Object.assign(p, { precio: v.precio, transf: v.transf ?? p.transf, stock: v.stock, talles: v.talles });
    frescas.set(p.id, Date.now());
    return true;
  } catch {
    return false;
  }
}
