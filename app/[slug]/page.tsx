import { AboutTimeline } from "../AboutTimeline";
import { LegacyBrandSync } from "../LegacyBrandSync";
import { brandFromTheme } from "../lib/brand";
import { SiteBuilderPage } from "../SiteBuilderPage";
import { SiteShell, type PageName } from "../SiteShell";
import { findBuilderPage, readPublishedSiteBuilderState } from "../lib/site-builder";
import { readShopProducts } from "../lib/shop-products";
import { readCmsState } from "../lib/cms";

export const dynamic = "force-dynamic";
export const revalidate = 0;

const legacyPages: PageName[] = ["ueber-uns", "team", "sponsoring", "shop", "news", "galerie"];

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const state = await readPublishedSiteBuilderState();
  const page = findBuilderPage(state, slug);
  if (!page?.enabled) return {};
  const heroImage = page.sections.find(section => section.visible && section.type === "hero")?.image;
  const canonical = `/${page.slug}`;
  return {
    title: page.title || page.name,
    description: page.description || undefined,
    alternates: { canonical },
    openGraph: {
      title: page.title || page.name,
      description: page.description || undefined,
      url: canonical,
      images: heroImage ? [{ url: heroImage }] : undefined,
      type: "website",
    },
    twitter: {
      card: "summary_large_image",
      title: page.title || page.name,
      description: page.description || undefined,
      images: heroImage ? [heroImage] : undefined,
    },
  };
}

export default async function ContentPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const state = await readPublishedSiteBuilderState();
  const builderPage = findBuilderPage(state, slug);

  if (builderPage?.enabled) {
    // Nur die Shop-Seite zeigt den Teamwear-Block; sonst waere es eine
    // Anfrage an Shopify bei jedem Aufruf von /team oder /galerie.
    const builderShop = slug === "shop" ? await readShopProducts((await readCmsState()).shopUrl) : [];
    return <SiteBuilderPage state={state} page={builderPage} shopProducts={builderShop} />;
  }

  if (legacyPages.includes(slug as PageName)) {
    const page = slug as PageName;
    // Nur fuer die Seiten, die den Teamwear-Block zeigen; sonst waere es eine
    // Anfrage an Shopify bei jedem Aufruf von /team oder /galerie.
    const shopProducts = page === "shop" ? await readShopProducts((await readCmsState()).shopUrl) : [];
    return <>
      <LegacyBrandSync
        logoUrl={state.theme.logoUrl}
        brandTop={state.theme.brandTop}
        brandBottom={state.theme.brandBottom}
        navCtaLabel={state.theme.navCtaLabel}
        navCtaUrl={state.theme.navCtaUrl}
      />
      <SiteShell
        page={page}
        brand={brandFromTheme(state.theme)}
        shopProducts={shopProducts}
      />
      {page === "ueber-uns" && <AboutTimeline />}
    </>;
  }

  return (
    <main style={{minHeight:"70vh",display:"grid",placeItems:"center",background:"#050d18",color:"#fff",textAlign:"center",padding:"40px"}}>
      <div><small style={{color:"var(--rascals-red)",fontWeight:900,letterSpacing:".18em"}}>404</small><h1>SEITE NICHT GEFUNDEN</h1><a href="/" style={{display:"inline-block",marginTop:"14px",padding:"12px 18px",borderRadius:8,background:"#9e210f",color:"#fff",textDecoration:"none",fontWeight:900}}>Zur Startseite →</a></div>
    </main>
  );
}
