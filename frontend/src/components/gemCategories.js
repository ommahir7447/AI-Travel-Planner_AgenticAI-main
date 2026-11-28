import { Landmark, TreePine, Mountain, PawPrint, Waves, Droplets, Home, Sparkles, Tent, Bird, Gem } from "lucide-react";
import { STATE_PLACES } from "../data/statePlaces";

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

const PHOTOS = Object.fromEntries(
  Object.entries(
    import.meta.glob("../assets/places/*.webp", { eager: true, query: "?url", import: "default" })
  ).map(([path, url]) => [path.split("/").pop().replace(".webp", ""), url])
);

const norm = (s) => s.toLowerCase().replace(/[^a-z]/g, "");

// Reuse the landing page's Wikimedia photos when a gem is the same place.
export function gemPhoto(gem) {
  const state = STATE_PLACES.find((s) => s.state === gem.state);
  const name = norm(gem.name);
  const match = state?.places.find((p) => {
    const pn = norm(p.name);
    return pn.length >= 4 && (name.startsWith(pn) || pn.startsWith(name));
  });
  return match ? PHOTOS[match.slug] : null;
}
