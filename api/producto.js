// Precio y talles al momento, leídos de la ficha pública del producto en la tienda. Solo lectura; no informa cantidades.
const TIENDA = 'https://www.bilair.com.ar/productos/';

export async function GET(request) {
  const slug = new URL(request.url).searchParams.get('slug') ?? '';
  if (!/^[A-Za-z0-9-]{3,90}$/.test(slug)) return Response.json({ error: 'slug' }, { status: 400 });
  try {
    const r = await fetch(`${TIENDA}${slug}/`, { signal: AbortSignal.timeout(6000), headers: { 'user-agent': 'Mozilla/5.0 (compatible; web de Bilair)' } });
    if (!r.ok) throw new Error(`tienda ${r.status}`);
    const raw = (await r.text()).match(/data-variants="([^"]*)"/)?.[1];
    if (!raw) throw new Error('sin variantes');
    const v = JSON.parse(raw.replaceAll('&quot;', '"').replaceAll('&#039;', "'").replaceAll('&amp;', '&'));
    const transf = Number(String(v[0].price_with_payment_discount_short ?? '').split(',')[0].replace(/\D/g, '')) || null;
    return Response.json(
      { precio: v[0].price_number, transf, stock: v.some((x) => x.available), talles: v.filter((x) => x.option0).map((x) => [x.option0, !!x.available]) },
      { headers: { 'cache-control': 'public, s-maxage=120, stale-while-revalidate=600' } },
    );
  } catch (e) {
    return Response.json({ error: String(e.message ?? e) }, { status: 502 });
  }
}
