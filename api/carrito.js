// Arma en la tienda (Tiendanube) un carrito con lo elegido en esta página y devuelve el enlace para pagarlo.
// Hace lo mismo que el botón "Agregar al carrito" de la tienda, una vez por prenda. No toca pagos ni pedidos.
const TIENDA = 'https://www.bilair.com.ar';
const AGENTE = 'Mozilla/5.0 (compatible; web de Bilair)';
const responder = (cuerpo, status = 200) => Response.json(cuerpo, { status, headers: { 'cache-control': 'no-store' } });
const sinEntidades = (s) => s.replaceAll('&quot;', '"').replaceAll('&#039;', "'").replaceAll('&amp;', '&');

async function variante({ slug, talle }) {
  const r = await fetch(`${TIENDA}/productos/${slug}/`, { signal: AbortSignal.timeout(8000), headers: { 'user-agent': AGENTE } });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(`tienda ${r.status}`);
  const raw = (await r.text()).match(/data-variants="([^"]*)"/)?.[1];
  if (!raw) throw new Error('sin variantes');
  return JSON.parse(sinEntidades(raw)).find((v) => (v.option0 ?? null) === talle) ?? null;
}

export async function POST(request) {
  let items;
  try {
    if (!request.headers.get('content-type')?.includes('application/json')) throw 0;
    items = (await request.json()).items.map(({ slug, talle, n }) => ({ slug, talle: talle ?? null, n }));
    const bien = ({ slug, talle, n }) =>
      /^[A-Za-z0-9-]{3,90}$/.test(slug) && (talle === null || (typeof talle === 'string' && talle.length < 12)) && Number.isInteger(n) && n > 0 && n <= 10;
    if (!items.length || items.length > 15 || !items.every(bien)) throw 0;
  } catch {
    return responder({ error: 'pedido' }, 400);
  }

  try {
    // Primero se mira que haya de todo, así no queda un carrito a medias
    const vs = await Promise.all(items.map(variante));
    const faltan = items.flatMap(({ slug, talle, n }, i) => {
      const v = vs[i];
      const hay = !v?.available ? 0 : typeof v.stock === 'number' ? v.stock : Infinity;
      return hay < n ? [{ slug, talle, hay }] : [];
    });
    if (faltan.length) return responder({ error: 'stock', faltan }, 409);

    const galletas = new Map();
    let carrito;
    for (const [i, { slug, talle, n }] of items.entries()) {
      const datos = new URLSearchParams({ add_to_cart: String(vs[i].product_id), quantity: String(n) });
      if (talle !== null) datos.set('variation[0]', talle);
      const r = await fetch(`${TIENDA}/comprar/`, {
        method: 'POST',
        body: datos,
        signal: AbortSignal.timeout(9000),
        headers: { 'user-agent': AGENTE, 'x-requested-with': 'XMLHttpRequest', cookie: [...galletas].map(([k, v]) => `${k}=${v}`).join('; ') },
      });
      for (const c of r.headers.getSetCookie()) {
        const [par] = c.split(';'), corte = par.indexOf('=');
        galletas.set(par.slice(0, corte), par.slice(corte + 1));
      }
      if (!r.ok) throw new Error(`tienda ${r.status}`);
      const d = await r.json();
      if (!d.success) {
        if (d.error_code === 'out_of_stock') return responder({ error: 'stock', faltan: [{ slug, talle, hay: null }] }, 409);
        throw new Error(d.error_code ?? 'no se agregó');
      }
      carrito = d.cart;
    }

    const url = carrito?.abandoned_checkout_url;
    const unidades = (carrito?.products ?? []).reduce((s, p) => s + p.quantity, 0);
    if (!url?.startsWith(`${TIENDA}/checkout/`) || unidades !== items.reduce((s, x) => s + x.n, 0)) throw new Error('carrito incompleto');
    return responder({ url });
  } catch (e) {
    return responder({ error: 'tienda', detalle: String(e.message ?? e) }, 502);
  }
}
