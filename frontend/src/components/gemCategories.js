import { Landmark, TreePine, Mountain, PawPrint, Waves, Droplets, Home, Sparkles, Tent, Bird, Gem } from "lucide-react";
import { STATE_PLACES, STATE_PHOTO_CREDITS } from "../data/statePlaces";
import GEM_PHOTO_CREDITS from "../data/gemPhotoCredits.json";

export const CATEGORY_ICON = {
  Heritage: Landmark,
  Nature: TreePine,
  Hills: Mountain,
  Wildlife: PawPrint,
  "Beach & Island": Waves,
  Waterfall: Droplets,
  "Village & Culture": Home,
  Spiritual: Sparkles,
  Adventure: Tent,
  "Lake & Wetland": Bird,
};

export function categoryIcon(category) {
  return CATEGORY_ICON[category] || Gem;
}

const byFileName = (modules) =>
  Object.fromEntries(Object.entries(modules).map(([path, url]) => [path.split("/").pop().replace(".webp", ""), url]));

// Landing-page photos (keyed by place slug) and hidden-gem photos (keyed by gem id),
// all from Wikimedia Commons. URLs only; the browser loads each image lazily.
const PLACE_PHOTOS = byFileName(import.meta.glob("../assets/places/*.webp", { eager: true, query: "?url", import: "default" }));
const GEM_PHOTOS = byFileName(import.meta.glob("../assets/gems/*.webp", { eager: true, query: "?url", import: "default" }));

const norm = (s) => s.toLowerCase().replace(/[^a-z]/g, "");

/** Photo for a gem as { src, credit: { author, license, url } }, or null when none was found. */
export function gemPhoto(gem) {
  if (GEM_PHOTOS[gem.id] && GEM_PHOTO_CREDITS[gem.id]) {
    const c = GEM_PHOTO_CREDITS[gem.id];
    return { src: GEM_PHOTOS[gem.id], credit: { author: c.author, license: c.license, url: c.url } };
  }
  // Otherwise reuse the landing page's photo when the gem is the same place.
  const state = STATE_PLACES.find((s) => s.state === gem.state);
  const name = norm(gem.name);
  const match = state?.places.find((p) => {
    const pn = norm(p.name);
    return pn.length >= 4 && (name.startsWith(pn) || pn.startsWith(name));
  });
  if (!match || !PLACE_PHOTOS[match.slug]) return null;
  const credit = STATE_PHOTO_CREDITS.find((c) => c.place === match.name);
  return { src: PLACE_PHOTOS[match.slug], credit: credit ? { author: credit.author, license: credit.license, url: credit.url } : null };
}
